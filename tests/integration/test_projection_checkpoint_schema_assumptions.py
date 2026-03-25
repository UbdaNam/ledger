from __future__ import annotations

import pytest

from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_projection_checkpoint_advancement_is_monotonic() -> None:
    event_store = await create_connected_event_store()
    try:
        projection_name = "projection:test-monotonic"

        initial = await event_store.ensure_projection_checkpoint(projection_name)
        after_10 = await event_store.advance_projection_checkpoint(projection_name, 10)
        after_7 = await event_store.advance_projection_checkpoint(projection_name, 7)

        assert initial == 0
        assert after_10 == 10
        assert after_7 == 10
    finally:
        await event_store.close()
