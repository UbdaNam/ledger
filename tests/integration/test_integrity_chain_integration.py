from __future__ import annotations

import pytest

from src.integrity.audit_chain import build_integrity_chain, verify_integrity_chain
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.upcasting import clear_event_history, seed_legacy_agent_session


@pytest.mark.asyncio
async def test_integrity_chain_verifies_real_persisted_history() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-integrity-pass", include_completion=True)

        events = await event_store.load_all_raw()
        expected_chain = build_integrity_chain(events)

        result = verify_integrity_chain(events, expected_chain)

        assert result.is_valid is True
        assert result.first_failing_global_position is None
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_integrity_chain_detects_controlled_tamper_on_persisted_history() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        await seed_legacy_agent_session(event_store, session_id="session-integrity-tamper", include_completion=True)

        baseline_events = await event_store.load_all_raw()
        expected_chain = build_integrity_chain(baseline_events)

        await event_store.execute("ALTER TABLE events DISABLE TRIGGER trg_events_no_update")
        try:
            await event_store.execute(
                """
                UPDATE events
                SET payload = payload || '{"decision":"tampered"}'::jsonb
                WHERE stream_id = $1 AND stream_position = 2
                """,
                "agent-session:session-integrity-tamper",
            )
        finally:
            await event_store.execute("ALTER TABLE events ENABLE TRIGGER trg_events_no_update")

        tampered_events = await event_store.load_all_raw()
        result = verify_integrity_chain(tampered_events, expected_chain)

        assert result.is_valid is False
        assert result.first_failing_global_position is not None
        assert result.expected_hash is not None
        assert result.actual_hash is not None
    finally:
        await event_store.close()
