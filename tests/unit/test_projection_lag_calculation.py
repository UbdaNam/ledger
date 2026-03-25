from __future__ import annotations

import pytest

from src.event_store import EventStore
from src.projections.daemon import ProjectionDaemon
from typing import cast


class _LagStore:
    def __init__(self, checkpoint: int, max_position: int) -> None:
        self._checkpoint = checkpoint
        self._max_position = max_position

    async def ensure_projection_checkpoint(self, _projection_name: str) -> int:
        return self._checkpoint

    async def max_global_position(self) -> int:
        return self._max_position


@pytest.mark.asyncio
async def test_lag_is_zero_when_checkpoint_is_ahead() -> None:
    daemon = ProjectionDaemon(cast(EventStore, _LagStore(checkpoint=12, max_position=10)), projections=[])

    snapshot = await daemon.compute_lag("projection:any")

    assert snapshot.lag == 0
    assert snapshot.checkpoint_position == 12
    assert snapshot.max_global_position == 10


@pytest.mark.asyncio
async def test_lag_is_positive_when_events_are_pending() -> None:
    daemon = ProjectionDaemon(cast(EventStore, _LagStore(checkpoint=7, max_position=11)), projections=[])

    snapshot = await daemon.compute_lag("projection:any")

    assert snapshot.lag == 4
