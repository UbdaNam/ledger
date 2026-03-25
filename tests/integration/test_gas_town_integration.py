from __future__ import annotations

import pytest

from src.integrity.gas_town import NEEDS_RECONCILIATION, READY_TO_CONTINUE, reconstruct_agent_context
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.upcasting import clear_event_history, seed_legacy_agent_session


@pytest.mark.asyncio
async def test_gas_town_recovery_complete_session_is_safe_to_continue() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-gas-complete", include_completion=True)

        reconstructed = await reconstruct_agent_context(event_store, "session-gas-complete", critical_tail_size=2)

        assert reconstructed.status == READY_TO_CONTINUE
        assert reconstructed.last_completed_action == "credit_analysis_completed"
        assert reconstructed.event_count == 2
        assert len(reconstructed.critical_recent_events) == 2
        assert reconstructed.critical_recent_events[-1]["payload"]["decision"] == "approved"
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_gas_town_recovery_incomplete_session_requires_reconciliation() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-gas-incomplete", include_completion=False)

        reconstructed = await reconstruct_agent_context(event_store, "session-gas-incomplete")

        assert reconstructed.status == NEEDS_RECONCILIATION
        assert reconstructed.pending_work_reason is not None
        assert "credit_analysis_completion" in reconstructed.pending_work_items
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_gas_town_recovery_uses_event_store_history_only() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-gas-source", include_completion=True)

        reconstructed = await reconstruct_agent_context(event_store, "session-gas-source")

        raw_events = await event_store.load_stream_raw("agent-session:session-gas-source")
        assert reconstructed.event_count == len(raw_events)
        assert reconstructed.critical_recent_events[0]["event_id"] == str(raw_events[0].event_id)
    finally:
        await event_store.close()
