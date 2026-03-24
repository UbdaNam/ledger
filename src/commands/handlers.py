from __future__ import annotations

from src.aggregates.agent_session import AgentSession
from src.aggregates.audit_ledger import AuditLedger
from src.aggregates.compliance_record import ComplianceRecord
from src.aggregates.loan_application import LoanApplication
from src.commands.compliance_audit_support import normalize_command_trace_metadata, require_trace_anchor
from src.commands.models import (
    CommandResult,
    CreditAnalysisCompletedCommand,
    ExtendAuditLinkChainCommand,
    GovernanceCommandResult,
    InitializeAuditLedgerCommand,
    InitializeComplianceRecordCommand,
    MarkComplianceReadinessCommand,
    RecordAuditEntryCommand,
    RecordComplianceCheckCommand,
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


def _compliance_stream_id(application_id: str) -> str:
    normalized_application_id = application_id.strip()
    if not normalized_application_id:
        raise DomainError("application_id must not be empty")
    return f"compliance:{normalized_application_id}"


def _audit_stream_id(audit_ledger_id: str) -> str:
    normalized_audit_ledger_id = audit_ledger_id.strip()
    if not normalized_audit_ledger_id:
        raise DomainError("audit_ledger_id must not be empty")
    return f"audit:{normalized_audit_ledger_id}"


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


async def _load_compliance_aggregate(
    event_store: EventStore,
    application_id: str,
) -> tuple[ComplianceRecord, list[StoredEvent], str]:
    stream_id = _compliance_stream_id(application_id)
    history = await event_store.load_stream(stream_id)
    aggregate = ComplianceRecord.replay(application_id, history)
    return aggregate, history, stream_id


async def _load_audit_aggregate(
    event_store: EventStore,
    audit_ledger_id: str,
) -> tuple[AuditLedger, list[StoredEvent], str]:
    stream_id = _audit_stream_id(audit_ledger_id)
    history = await event_store.load_stream(stream_id)
    aggregate = AuditLedger.replay(audit_ledger_id, history)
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


def _governance_command_trace_metadata(
    command: InitializeComplianceRecordCommand
    | RecordComplianceCheckCommand
    | MarkComplianceReadinessCommand
    | InitializeAuditLedgerCommand
    | RecordAuditEntryCommand
    | ExtendAuditLinkChainCommand,
) -> dict[str, str]:
    return normalize_command_trace_metadata(
        command_id=command.command_id,
        correlation_id=command.correlation_id,
        causation_id=command.causation_id,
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


async def handle_initialize_compliance_record(
    command: InitializeComplianceRecordCommand,
    event_store: EventStore,
) -> GovernanceCommandResult:
    compliance, _, compliance_stream_id = await _load_compliance_aggregate(event_store, command.application_id)
    trace_metadata = _governance_command_trace_metadata(command)

    compliance_event = compliance.decide_initialize().model_copy(update={"metadata": trace_metadata})

    expected_version = await event_store.stream_version(compliance_stream_id)
    persisted_events = await event_store.append(
        stream_id=compliance_stream_id,
        events=[compliance_event],
        expected_version=expected_version,
        stream_metadata={"application_id": command.application_id.strip()},
    )
    updated_version = await event_store.stream_version(compliance_stream_id)

    return GovernanceCommandResult(
        command_name="handle_initialize_compliance_record",
        stream_ids=(compliance_stream_id,),
        appended_event_count=len(persisted_events),
        stream_versions={compliance_stream_id: updated_version},
    )


async def handle_record_compliance_check(
    command: RecordComplianceCheckCommand,
    event_store: EventStore,
) -> GovernanceCommandResult:
    compliance, _, compliance_stream_id = await _load_compliance_aggregate(event_store, command.application_id)
    trace_metadata = _governance_command_trace_metadata(command)

    compliance_event = compliance.decide_record_check(
        check_name=command.check_name,
        outcome=command.outcome,
        details=command.details,
    ).model_copy(update={"metadata": trace_metadata})

    expected_version = await event_store.stream_version(compliance_stream_id)
    persisted_events = await event_store.append(
        stream_id=compliance_stream_id,
        events=[compliance_event],
        expected_version=expected_version,
        stream_metadata={"application_id": command.application_id.strip()},
    )
    updated_version = await event_store.stream_version(compliance_stream_id)

    return GovernanceCommandResult(
        command_name="handle_record_compliance_check",
        stream_ids=(compliance_stream_id,),
        appended_event_count=len(persisted_events),
        stream_versions={compliance_stream_id: updated_version},
    )


async def handle_mark_compliance_readiness(
    command: MarkComplianceReadinessCommand,
    event_store: EventStore,
) -> GovernanceCommandResult:
    compliance, _, compliance_stream_id = await _load_compliance_aggregate(event_store, command.application_id)
    trace_metadata = _governance_command_trace_metadata(command)

    compliance_event = compliance.decide_mark_readiness(reason=command.reason).model_copy(update={"metadata": trace_metadata})

    expected_version = await event_store.stream_version(compliance_stream_id)
    persisted_events = await event_store.append(
        stream_id=compliance_stream_id,
        events=[compliance_event],
        expected_version=expected_version,
        stream_metadata={"application_id": command.application_id.strip()},
    )
    updated_version = await event_store.stream_version(compliance_stream_id)

    return GovernanceCommandResult(
        command_name="handle_mark_compliance_readiness",
        stream_ids=(compliance_stream_id,),
        appended_event_count=len(persisted_events),
        stream_versions={compliance_stream_id: updated_version},
    )


async def handle_initialize_audit_ledger(
    command: InitializeAuditLedgerCommand,
    event_store: EventStore,
) -> GovernanceCommandResult:
    audit_ledger, _, audit_stream_id = await _load_audit_aggregate(event_store, command.audit_ledger_id)
    trace_metadata = _governance_command_trace_metadata(command)

    audit_event = audit_ledger.decide_initialize().model_copy(update={"metadata": trace_metadata})

    expected_version = await event_store.stream_version(audit_stream_id)
    persisted_events = await event_store.append(
        stream_id=audit_stream_id,
        events=[audit_event],
        expected_version=expected_version,
        stream_metadata={"audit_ledger_id": command.audit_ledger_id.strip()},
    )
    updated_version = await event_store.stream_version(audit_stream_id)

    return GovernanceCommandResult(
        command_name="handle_initialize_audit_ledger",
        stream_ids=(audit_stream_id,),
        appended_event_count=len(persisted_events),
        stream_versions={audit_stream_id: updated_version},
    )


async def handle_record_audit_entry(
    command: RecordAuditEntryCommand,
    event_store: EventStore,
) -> GovernanceCommandResult:
    audit_ledger, _, audit_stream_id = await _load_audit_aggregate(event_store, command.audit_ledger_id)

    has_explicit_trace = bool((command.correlation_id or "").strip() or (command.causation_id or "").strip())
    has_explicit_link = bool((command.linked_stream_id or "").strip() and (command.linked_event_reference or "").strip())
    if not has_explicit_trace and not has_explicit_link:
        raise DomainError(
            "audit entry requires correlation_id/causation_id or explicit linked_stream_id + linked_event_reference"
        )

    trace_metadata = _governance_command_trace_metadata(command)
    require_trace_anchor(
        trace_metadata,
        linked_stream_id=command.linked_stream_id,
        linked_event_reference=command.linked_event_reference,
    )

    audit_event = audit_ledger.decide_record_entry(
        action_type=command.action_type,
        actor_type=command.actor_type,
        action_payload=command.action_payload,
        linked_stream_id=command.linked_stream_id,
        linked_event_reference=command.linked_event_reference,
    ).model_copy(update={"metadata": trace_metadata})

    expected_version = await event_store.stream_version(audit_stream_id)
    persisted_events = await event_store.append(
        stream_id=audit_stream_id,
        events=[audit_event],
        expected_version=expected_version,
        stream_metadata={"audit_ledger_id": command.audit_ledger_id.strip()},
    )
    updated_version = await event_store.stream_version(audit_stream_id)

    return GovernanceCommandResult(
        command_name="handle_record_audit_entry",
        stream_ids=(audit_stream_id,),
        appended_event_count=len(persisted_events),
        stream_versions={audit_stream_id: updated_version},
    )


async def handle_extend_audit_link_chain(
    command: ExtendAuditLinkChainCommand,
    event_store: EventStore,
) -> GovernanceCommandResult:
    audit_ledger, _, audit_stream_id = await _load_audit_aggregate(event_store, command.audit_ledger_id)
    trace_metadata = _governance_command_trace_metadata(command)
    require_trace_anchor(
        trace_metadata,
        linked_stream_id=command.linked_stream_id,
        linked_event_reference=command.linked_event_reference,
    )

    audit_event = audit_ledger.decide_extend_link_chain(
        linked_stream_id=command.linked_stream_id,
        linked_event_reference=command.linked_event_reference,
    ).model_copy(update={"metadata": trace_metadata})

    expected_version = await event_store.stream_version(audit_stream_id)
    persisted_events = await event_store.append(
        stream_id=audit_stream_id,
        events=[audit_event],
        expected_version=expected_version,
        stream_metadata={"audit_ledger_id": command.audit_ledger_id.strip()},
    )
    updated_version = await event_store.stream_version(audit_stream_id)

    return GovernanceCommandResult(
        command_name="handle_extend_audit_link_chain",
        stream_ids=(audit_stream_id,),
        appended_event_count=len(persisted_events),
        stream_versions={audit_stream_id: updated_version},
    )
