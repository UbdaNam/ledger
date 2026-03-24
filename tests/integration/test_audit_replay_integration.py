from __future__ import annotations

from uuid import uuid4

import pytest

from src.aggregates.audit_ledger import AuditLedger
from src.commands.handlers import handle_initialize_audit_ledger, handle_record_audit_entry
from src.commands.models import InitializeAuditLedgerCommand, RecordAuditEntryCommand
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_audit_replay_from_persisted_events_matches_expected_state() -> None:
    event_store = await create_connected_event_store()
    try:
        ledger_id = f"ledger-{uuid4()}"

        await handle_initialize_audit_ledger(
            InitializeAuditLedgerCommand(audit_ledger_id=ledger_id),
            event_store,
        )
        await handle_record_audit_entry(
            RecordAuditEntryCommand(
                audit_ledger_id=ledger_id,
                action_type="compliance_initialized",
                actor_type="system",
                action_payload={"application_id": "app-1"},
                linked_stream_id="compliance:app-1",
                linked_event_reference="compliance:app-1#1",
            ),
            event_store,
        )

        persisted_events = await event_store.load_stream(f"audit:{ledger_id}")
        replayed = AuditLedger.replay(ledger_id, persisted_events)

        assert replayed.initialized is True
        assert replayed.lifecycle_phase == "active"
        assert replayed.entry_count == 1
        assert replayed.entries[0].linked_stream_id == "compliance:app-1"
        assert replayed.last_event_version == 2
    finally:
        await event_store.close()
