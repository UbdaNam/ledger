from __future__ import annotations

from uuid import uuid4

import pytest

from src.commands.handlers import (
    handle_initialize_audit_ledger,
    handle_initialize_compliance_record,
    handle_mark_compliance_readiness,
    handle_record_audit_entry,
    handle_record_compliance_check,
)
from src.commands.models import (
    InitializeAuditLedgerCommand,
    InitializeComplianceRecordCommand,
    MarkComplianceReadinessCommand,
    RecordAuditEntryCommand,
    RecordComplianceCheckCommand,
)
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_cross_stream_compliance_audit_events_preserve_trace_metadata() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        ledger_id = f"ledger-{uuid4()}"
        correlation_id = f"corr-{uuid4()}"
        causation_id = f"cause-{uuid4()}"

        await handle_initialize_compliance_record(
            InitializeComplianceRecordCommand(
                application_id=application_id,
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )
        await handle_record_compliance_check(
            RecordComplianceCheckCommand(
                application_id=application_id,
                check_name="kyc",
                outcome="pass",
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )
        await handle_mark_compliance_readiness(
            MarkComplianceReadinessCommand(
                application_id=application_id,
                reason="all checks complete",
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )

        await handle_initialize_audit_ledger(
            InitializeAuditLedgerCommand(
                audit_ledger_id=ledger_id,
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )
        await handle_record_audit_entry(
            RecordAuditEntryCommand(
                audit_ledger_id=ledger_id,
                action_type="compliance_ready",
                actor_type="system",
                action_payload={"application_id": application_id},
                linked_stream_id=f"compliance:{application_id}",
                linked_event_reference=f"compliance:{application_id}#3",
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )

        compliance_events = await event_store.load_stream(f"compliance:{application_id}")
        audit_events = await event_store.load_stream(f"audit:{ledger_id}")

        assert compliance_events[-1].metadata["correlation_id"] == correlation_id
        assert compliance_events[-1].metadata["causation_id"] == causation_id
        assert audit_events[-1].metadata["correlation_id"] == correlation_id
        assert audit_events[-1].metadata["causation_id"] == causation_id
    finally:
        await event_store.close()
