from __future__ import annotations

from src.aggregates.agent_session import AgentSession
from src.aggregates.loan_application import LoanApplication
from src.commands.models import (
    CommandResult,
    CreditAnalysisCompletedCommand,
    SubmitApplicationCommand,
)
from src.event_store import EventStore, StreamAppendRequest
from src.models.events import (
    DomainError,
    OptimisticConcurrencyError,
    StoredEvent,
    normalize_trace_metadata,
)


def _loan_stream_id(application_id: str) -> str:
    normalized_application_id = application_id.strip()
    if not normalized_application_id:
        raise DomainError("application_id must not be empty")
    return f"loan:{normalized_application_id}"


def _session_stream_id(session_id: str) -> str:
    normalized_session_id = session_id.strip()
    if not normalized_session_id:
        raise DomainError("session_id must not be empty")
    return f"agent-session:{normalized_session_id}"


async def _load_loan_aggregate(event_store: EventStore, application_id: str) -> tuple[LoanApplication, list[StoredEvent], str]:
    stream_id = _loan_stream_id(application_id)
    history = await event_store.load_stream(stream_id)
    aggregate = LoanApplication.replay(application_id, history)
    return aggregate, history, stream_id


async def _load_session_aggregate(event_store: EventStore, session_id: str) -> tuple[AgentSession, list[StoredEvent], str]:
    stream_id = _session_stream_id(session_id)
    history = await event_store.load_stream(stream_id)
    aggregate = AgentSession.replay(session_id, history)
    return aggregate, history, stream_id


def _command_trace_metadata(command: SubmitApplicationCommand | CreditAnalysisCompletedCommand) -> dict[str, str]:
    fallback_command_id = command.command_id.strip()
    if not fallback_command_id:
        raise DomainError("command_id must not be empty")
    return normalize_trace_metadata(
        {},
        default_correlation_id=(command.correlation_id or fallback_command_id),
        default_causation_id=(command.causation_id or fallback_command_id),
    )


async def handle_submit_application(command: SubmitApplicationCommand, event_store: EventStore) -> CommandResult:
    loan, _, loan_stream_id = await _load_loan_aggregate(event_store, command.application_id)
    trace_metadata = _command_trace_metadata(command)
    submission_event = loan.decide_submit(
        applicant_id=command.applicant_id,
        requested_amount=command.requested_amount,
    ).model_copy(update={"metadata": trace_metadata})

    expected_loan_version = await event_store.stream_version(loan_stream_id)
    persisted_events = await event_store.append(
        stream_id=loan_stream_id,
        events=[submission_event],
        expected_version=expected_loan_version,
        stream_metadata={"application_id": command.application_id.strip()},
    )
    updated_loan_version = await event_store.stream_version(loan_stream_id)

    return CommandResult(
        command_name="handle_submit_application",
        stream_ids=(loan_stream_id,),
        appended_event_count=len(persisted_events),
        loan_stream_version=updated_loan_version,
        session_stream_version=None,
    )


async def handle_credit_analysis_completed(
    command: CreditAnalysisCompletedCommand,
    event_store: EventStore,
) -> CommandResult:
    loan, _, loan_stream_id = await _load_loan_aggregate(event_store, command.application_id)
    session, _, session_stream_id = await _load_session_aggregate(event_store, command.session_id)
    trace_metadata = _command_trace_metadata(command)

    session.ensure_context_first_completion_allowed(expected_model_version=command.model_version)
    loan_event = loan.decide_credit_analysis_completed(
        decision=command.decision,
        score_band=command.score_band,
    ).model_copy(update={"metadata": trace_metadata})
    session_event = session.new_credit_analysis_completed_event(
        application_id=command.application_id,
        decision=command.decision,
        model_version=command.model_version,
    ).model_copy(update={"metadata": trace_metadata})

    expected_loan_version = await event_store.stream_version(loan_stream_id)
    expected_session_version = await event_store.stream_version(session_stream_id)

    try:
        persisted_events = await event_store.append_to_streams_atomic(
            [
                StreamAppendRequest(
                    stream_id=loan_stream_id,
                    events=[loan_event],
                    expected_version=expected_loan_version,
                    stream_metadata={"application_id": command.application_id.strip()},
                ),
                StreamAppendRequest(
                    stream_id=session_stream_id,
                    events=[session_event],
                    expected_version=expected_session_version,
                    stream_metadata={
                        "session_id": command.session_id.strip(),
                        "application_id": command.application_id.strip(),
                    },
                ),
            ]
        )
    except OptimisticConcurrencyError as exc:
        # loser-side correctness path: reload -> replay -> re-evaluate (no blind retry append)
        reloaded_loan, _, _ = await _load_loan_aggregate(event_store, command.application_id)
        reloaded_session, _, _ = await _load_session_aggregate(event_store, command.session_id)
        try:
            reloaded_session.ensure_context_first_completion_allowed(expected_model_version=command.model_version)
            reloaded_loan.decide_credit_analysis_completed(
                decision=command.decision,
                score_band=command.score_band,
            )
        except DomainError as reevaluation_error:
            raise DomainError(
                "optimistic concurrency lost; state reloaded, replayed, and re-evaluated with rejection: "
                f"{reevaluation_error}"
            ) from exc

        raise DomainError(
            "optimistic concurrency lost; state reloaded, replayed, and re-evaluated; no blind retry executed"
        ) from exc

    updated_loan_version = await event_store.stream_version(loan_stream_id)
    updated_session_version = await event_store.stream_version(session_stream_id)

    return CommandResult(
        command_name="handle_credit_analysis_completed",
        stream_ids=(loan_stream_id, session_stream_id),
        appended_event_count=len(persisted_events),
        loan_stream_version=updated_loan_version,
        session_stream_version=updated_session_version,
    )
