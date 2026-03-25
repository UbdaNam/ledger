from __future__ import annotations

import pytest

from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_rebuild_produces_same_terminal_checkpoint_positions() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        await seed_projection_history(event_store)

        daemon = ProjectionDaemon(event_store, batch_size=100)
        await daemon.run_until_caught_up()
        incremental_checkpoints = {
            projection.projection_name: await event_store.get_projection_checkpoint(projection.projection_name)
            for projection in daemon.projections
        }

        await daemon.rebuild_all()
        rebuilt_checkpoints = {
            projection.projection_name: await event_store.get_projection_checkpoint(projection.projection_name)
            for projection in daemon.projections
        }

        assert rebuilt_checkpoints == incremental_checkpoints
    finally:
        await event_store.close()
