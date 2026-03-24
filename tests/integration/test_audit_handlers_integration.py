from __future__ import annotations

from uuid import uuid4

import pytest

from src.aggregates.audit_ledger import AuditLedger
from src.commands.handlers import (
    handle_extend_audit_link_chain,
    handle_initialize_audit_ledger,
    handle_record_audit_entry,
)
from src.commands.models import (
    ExtendAuditLinkChainCommand,
    InitializeAuditLedgerCommand,
    RecordAuditEntryCommand,
)
from src.models.events import DomainError
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_audit_handlers_persist_and_replay_from_real_store() -> None:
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
                action_type="compliance_check_recorded",
                actor_type="system",
                action_payload={"check": "kyc", "outcome": "pass"},
                linked_stream_id="compliance:app-xyz",
                linked_event_reference="compliance:app-xyz#2",
            ),
            event_store,
        )
        await handle_extend_audit_link_chain(
            ExtendAuditLinkChainCommand(
                audit_ledger_id=ledger_id,
                linked_stream_id="loan:app-xyz",
                linked_event_reference="loan:app-xyz#3",
            ),
            event_store,
        )

        stream_id = f"audit:{ledger_id}"
        persisted_events = await event_store.load_stream(stream_id)
        replayed = AuditLedger.replay(ledger_id, persisted_events)

        assert len(persisted_events) == 3
        assert persisted_events[0].event_type == "audit.ledger_initialized"
        assert persisted_events[1].event_type == "audit.entry_recorded"
        assert persisted_events[2].event_type == "audit.link_chain_extended"
        assert replayed.lifecycle_phase == "active"
        assert replayed.entry_count == 1
        assert replayed.link_chain == (("loan:app-xyz", "loan:app-xyz#3"),)
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_audit_handler_rejects_orphan_entry_without_trace_anchor_or_link() -> None:
    event_store = await create_connected_event_store()
    try:
        ledger_id = f"ledger-{uuid4()}"

        await handle_initialize_audit_ledger(
            InitializeAuditLedgerCommand(audit_ledger_id=ledger_id),
            event_store,
        )

        with pytest.raises(DomainError, match="requires correlation_id/causation_id"):
            await handle_record_audit_entry(
                RecordAuditEntryCommand(
                    audit_ledger_id=ledger_id,
                    action_type="orphan_action",
                    actor_type="system",
                    action_payload={"note": "no-link-no-trace"},
                    linked_stream_id=None,
                    linked_event_reference=None,
                    correlation_id="",
                    causation_id="",
                ),
                event_store,
            )
    finally:
        await event_store.close()
