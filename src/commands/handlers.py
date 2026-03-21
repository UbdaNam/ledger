from __future__ import annotations

from dataclasses import dataclass

from src.aggregates.agent_session import AgentSession
from src.aggregates.loan_application import LoanApplication
from src.event_store import EventStore
from src.models.events import DomainError, StoredEvent

# Minimum Feature 2 event catalog (implemented first by request order)
LOAN_APPLICATION_SUBMITTED = "loan.application_submitted"
LOAN_CREDIT_ANALYSIS_COMPLETED = "loan.credit_analysis_completed"
AGENT_SESSION_CONTEXT_LOADED = "agent.session_context_loaded"
AGENT_CREDIT_ANALYSIS_COMPLETED = "agent.credit_analysis_completed"


@dataclass(frozen=True)
class SubmitApplicationCommand:
    application_id: str
    applicant_id: str
    requested_amount: float


@dataclass(frozen=True)
class CreditAnalysisCompletedCommand:
    application_id: str
    session_id: str
    decision: str
    score_band: str


@dataclass(frozen=True)
class CommandResult:
    command_name: str
    stream_ids: tuple[str, ...]
    appended_event_count: int
    loan_stream_version: int
    session_stream_version: int | None = None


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


async def handle_submit_application(command: SubmitApplicationCommand, event_store: EventStore) -> CommandResult:
    loan, _, loan_stream_id = await _load_loan_aggregate(event_store, command.application_id)
    submission_event = loan.decide_submit(
        applicant_id=command.applicant_id,
        requested_amount=command.requested_amount,
    )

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

    session.ensure_context_first_completion_allowed()
    loan_event = loan.decide_credit_analysis_completed(
        decision=command.decision,
        score_band=command.score_band,
    )
    session_event = session.new_credit_analysis_completed_event(
        application_id=command.application_id,
        decision=command.decision,
    )

    expected_loan_version = await event_store.stream_version(loan_stream_id)
    expected_session_version = await event_store.stream_version(session_stream_id)

    persisted_loan_events = await event_store.append(
        stream_id=loan_stream_id,
        events=[loan_event],
        expected_version=expected_loan_version,
        stream_metadata={"application_id": command.application_id.strip()},
    )
    persisted_session_events = await event_store.append(
        stream_id=session_stream_id,
        events=[session_event],
        expected_version=expected_session_version,
        stream_metadata={
            "session_id": command.session_id.strip(),
            "application_id": command.application_id.strip(),
        },
    )

    updated_loan_version = await event_store.stream_version(loan_stream_id)
    updated_session_version = await event_store.stream_version(session_stream_id)

    return CommandResult(
        command_name="handle_credit_analysis_completed",
        stream_ids=(loan_stream_id, session_stream_id),
        appended_event_count=len(persisted_loan_events) + len(persisted_session_events),
        loan_stream_version=updated_loan_version,
        session_stream_version=updated_session_version,
    )
