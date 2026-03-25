from __future__ import annotations

import pytest

from src.integrity.gas_town import NEEDS_RECONCILIATION, READY_TO_CONTINUE, reconstruct_agent_context
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.upcasting import clear_event_history, seed_legacy_agent_session


@pytest.mark.asyncio
async def test_reconstruct_agent_context_ready_to_continue_for_complete_history() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-ready", include_completion=True)

        reconstructed = await reconstruct_agent_context(event_store, "session-ready")

        assert reconstructed.status == READY_TO_CONTINUE
        assert reconstructed.last_completed_action == "credit_analysis_completed"
        assert reconstructed.pending_work_items == ()
        assert reconstructed.event_count == 2
        assert reconstructed.critical_recent_events[-1]["event_type"] == "agent.credit_analysis_completed"
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_reconstruct_agent_context_flags_reconciliation_for_partial_history() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-partial", include_completion=False)

        reconstructed = await reconstruct_agent_context(event_store, "session-partial")

        assert reconstructed.status == NEEDS_RECONCILIATION
        assert reconstructed.last_completed_action == "context_loaded"
        assert "credit_analysis_completion" in reconstructed.pending_work_items
        assert reconstructed.pending_work_reason is not None
        assert reconstructed.event_count == 1
    finally:
        await event_store.close()
