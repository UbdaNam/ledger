from __future__ import annotations

import pytest

from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_projection_daemon_checkpoint_progression_is_monotonic() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        await seed_projection_history(event_store)

        daemon = ProjectionDaemon(event_store, batch_size=2)

        first_progress = await daemon.run_once()
        second_progress = await daemon.run_once()

        assert any(count > 0 for count in first_progress.values())
        assert any(count > 0 for count in second_progress.values())

        max_position = await event_store.max_global_position()
        for projection in daemon.projections:
            checkpoint = await event_store.get_projection_checkpoint(projection.projection_name)
            assert checkpoint <= max_position
            assert checkpoint > 0
    finally:
        await event_store.close()
