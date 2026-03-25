from __future__ import annotations

import pytest

from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_projection_daemon_updates_all_projection_tables() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        application_id, session_id, ledger_id = await seed_projection_history(event_store)

        daemon = ProjectionDaemon(event_store, batch_size=100)
        await daemon.run_until_caught_up()

        app_row = await event_store.fetchrow(
            "SELECT application_id FROM application_summary_projection WHERE application_id = $1",
            application_id,
        )
        session_row = await event_store.fetchrow(
            "SELECT session_id FROM agent_performance_projection WHERE session_id = $1",
            session_id,
        )
        audit_row = await event_store.fetchrow(
            "SELECT view_id FROM compliance_audit_projection WHERE view_id = $1",
            f"audit:{ledger_id}",
        )

        assert app_row is not None
        assert session_row is not None
        assert audit_row is not None

        lags = await daemon.compute_all_lags()
        assert all(snapshot.lag == 0 for snapshot in lags)
    finally:
        await event_store.close()
