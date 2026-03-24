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
async def test_trace_chain_is_coherent_across_compliance_and_audit_streams() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        ledger_id = f"ledger-{uuid4()}"
        correlation_id = f"corr-{uuid4()}"

        # build causation chain explicitly
        c1 = f"cause-{uuid4()}"
        c2 = f"cause-{uuid4()}"
        c3 = f"cause-{uuid4()}"

        await handle_initialize_compliance_record(
            InitializeComplianceRecordCommand(
                application_id=application_id,
                correlation_id=correlation_id,
                causation_id=c1,
            ),
            event_store,
        )
        await handle_record_compliance_check(
            RecordComplianceCheckCommand(
                application_id=application_id,
                check_name="kyc",
                outcome="pass",
                correlation_id=correlation_id,
                causation_id=c2,
            ),
            event_store,
        )
        await handle_mark_compliance_readiness(
            MarkComplianceReadinessCommand(
                application_id=application_id,
                reason="ready for review",
                correlation_id=correlation_id,
                causation_id=c3,
            ),
            event_store,
        )

        await handle_initialize_audit_ledger(
            InitializeAuditLedgerCommand(
                audit_ledger_id=ledger_id,
                correlation_id=correlation_id,
                causation_id=c3,
            ),
            event_store,
        )
        await handle_record_audit_entry(
            RecordAuditEntryCommand(
                audit_ledger_id=ledger_id,
                action_type="compliance_ready",
                actor_type="policy_engine",
                action_payload={"application_id": application_id, "step": "ready"},
                linked_stream_id=f"compliance:{application_id}",
                linked_event_reference=f"compliance:{application_id}#3",
                correlation_id=correlation_id,
                causation_id=c3,
            ),
            event_store,
        )

        compliance_events = await event_store.load_stream(f"compliance:{application_id}")
        audit_events = await event_store.load_stream(f"audit:{ledger_id}")

        compliance_trace = {
            (event.stream_position, event.metadata.get("correlation_id"), event.metadata.get("causation_id"))
            for event in compliance_events
        }
        audit_trace = {
            (event.stream_position, event.metadata.get("correlation_id"), event.metadata.get("causation_id"))
            for event in audit_events
        }

        assert all(item[1] == correlation_id for item in compliance_trace)
        assert all(item[1] == correlation_id for item in audit_trace)
        assert c3 in {item[2] for item in compliance_trace}
        assert c3 in {item[2] for item in audit_trace}
        assert audit_events[-1].payload["linked_stream_id"] == f"compliance:{application_id}"
        assert audit_events[-1].payload["linked_event_reference"] == f"compliance:{application_id}#3"
    finally:
        await event_store.close()
