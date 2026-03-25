from __future__ import annotations

import pytest

from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_projection_daemon_restart_resumes_from_checkpoint() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        _, session_id, _ = await seed_projection_history(event_store)

        first_daemon = ProjectionDaemon(event_store, batch_size=1)
        await first_daemon.run_once()

        intermediate_checkpoints = {
            projection.projection_name: await event_store.get_projection_checkpoint(projection.projection_name)
            for projection in first_daemon.projections
        }
        assert all(value > 0 for value in intermediate_checkpoints.values())

        restarted_daemon = ProjectionDaemon(event_store, batch_size=50)
        await restarted_daemon.run_until_caught_up()

        max_position = await event_store.max_global_position()
        for projection in restarted_daemon.projections:
            checkpoint = await event_store.get_projection_checkpoint(projection.projection_name)
            assert checkpoint == max_position

        row = await event_store.fetchrow(
            "SELECT completion_count FROM agent_performance_projection WHERE session_id = $1",
            session_id,
        )
        assert row is not None
        assert int(row["completion_count"]) == 1
    finally:
        await event_store.close()
