from __future__ import annotations

from uuid import uuid4

from src.commands.handlers import (
    handle_initialize_audit_ledger,
    handle_initialize_compliance_record,
    handle_mark_compliance_readiness,
    handle_record_audit_entry,
    handle_record_compliance_check,
    handle_submit_application,
)
from src.commands.models import (
    InitializeAuditLedgerCommand,
    InitializeComplianceRecordCommand,
    MarkComplianceReadinessCommand,
    RecordAuditEntryCommand,
    RecordComplianceCheckCommand,
    SubmitApplicationCommand,
)
from src.event_store import EventStore
from src.models.domain_event_types import AGENT_SESSION_CONTEXT_LOADED
from src.models.events import BaseEvent


async def clear_projection_state(event_store: EventStore) -> None:
    await event_store.execute(
        """
        TRUNCATE TABLE
            outbox,
            events,
            event_streams,
            application_summary_projection,
            agent_performance_projection,
            compliance_audit_projection,
            projection_checkpoints
        RESTART IDENTITY CASCADE
        """
    )


async def seed_events(event_store: EventStore, stream_id: str, events: list[BaseEvent], *, expected_version: int = 0) -> None:
    await event_store.append(
        stream_id=stream_id,
        events=events,
        expected_version=expected_version,
    )


async def checkpoint_value(event_store: EventStore, projection_name: str) -> int:
    return await event_store.get_projection_checkpoint(projection_name)


async def seed_projection_history(event_store: EventStore) -> tuple[str, str, str]:
    application_id = f"app-{uuid4()}"
    session_id = f"session-{uuid4()}"
    ledger_id = f"ledger-{uuid4()}"

    await handle_submit_application(
        SubmitApplicationCommand(
            application_id=application_id,
            applicant_id="projection-applicant",
            requested_amount=4200.0,
        ),
        event_store,
    )

    await event_store.append(
        stream_id=f"agent-session:{session_id}",
        events=[
            BaseEvent(
                event_type=AGENT_SESSION_CONTEXT_LOADED,
                event_version=1,
                payload={
                    "session_id": session_id,
                    "context_source": "integration-test",
                    "model_version": "credit-v1",
                },
                metadata={},
            )
        ],
        expected_version=0,
    )

    await event_store.append(
        stream_id=f"agent-session:{session_id}",
        events=[
            BaseEvent(
                event_type="agent.credit_analysis_completed",
                event_version=1,
                payload={
                    "session_id": session_id,
                    "application_id": application_id,
                    "decision": "approved",
                    "model_version": "credit-v1",
                },
                metadata={},
            )
        ],
        expected_version=1,
    )

    await handle_initialize_compliance_record(
        InitializeComplianceRecordCommand(application_id=application_id),
        event_store,
    )
    await handle_record_compliance_check(
        RecordComplianceCheckCommand(
            application_id=application_id,
            check_name="kyc",
            outcome="pass",
        ),
        event_store,
    )
    await handle_record_compliance_check(
        RecordComplianceCheckCommand(
            application_id=application_id,
            check_name="sanctions",
            outcome="waived",
        ),
        event_store,
    )
    await handle_mark_compliance_readiness(
        MarkComplianceReadinessCommand(application_id=application_id, reason="all checks complete"),
        event_store,
    )

    await handle_initialize_audit_ledger(
        InitializeAuditLedgerCommand(audit_ledger_id=ledger_id),
        event_store,
    )
    await handle_record_audit_entry(
        RecordAuditEntryCommand(
            audit_ledger_id=ledger_id,
            action_type="compliance_ready",
            actor_type="system",
            action_payload={"application_id": application_id},
            linked_stream_id=f"compliance:{application_id}",
            linked_event_reference=f"compliance:{application_id}#4",
        ),
        event_store,
    )

    return application_id, session_id, ledger_id
