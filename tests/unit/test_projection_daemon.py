from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from src.event_store import EventStore
from src.models.events import StoredEvent
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.domain_events import build_stored_event


@dataclass
class _FakeProjection:
    projection_name: str
    applied_positions: list[int]

    async def apply_event(self, event_store: EventStore, event: StoredEvent) -> bool:
        _ = event_store
        self.applied_positions.append(event.global_position)
        return True

    async def reset(self, event_store: EventStore) -> None:
        _ = event_store
        self.applied_positions.clear()


class _FakeStore:
    def __init__(self, events: list[StoredEvent]) -> None:
        self._events = events
        self._checkpoints: dict[str, int] = {}

    async def ensure_projection_checkpoint(self, projection_name: str) -> int:
        self._checkpoints.setdefault(projection_name, 0)
        return self._checkpoints[projection_name]

    async def load_all(self, after_global_position: int = 0, limit: int = 500) -> list[StoredEvent]:
        return [
            event for event in self._events if event.global_position > after_global_position
        ][:limit]

    async def advance_projection_checkpoint(self, projection_name: str, last_seen_global_position: int) -> int:
        current = self._checkpoints.get(projection_name, 0)
        self._checkpoints[projection_name] = max(current, last_seen_global_position)
        return self._checkpoints[projection_name]

    async def max_global_position(self) -> int:
        if not self._events:
            return 0
        return max(event.global_position for event in self._events)


def test_projection_daemon_processes_events_in_global_order() -> None:
    events = [
        build_stored_event(
            stream_id="s-1",
            stream_position=1,
            event_type="event.1",
            payload={},
        ).model_copy(update={"global_position": 5}),
        build_stored_event(
            stream_id="s-1",
            stream_position=2,
            event_type="event.2",
            payload={},
        ).model_copy(update={"global_position": 6}),
    ]
    fake_store = _FakeStore(events)
    projection = _FakeProjection("projection:test", [])
    daemon = ProjectionDaemon(cast(EventStore, fake_store), projections=[projection], batch_size=100)

    import asyncio

    asyncio.run(daemon.run_once())

    assert projection.applied_positions == [5, 6]


def test_projection_daemon_compute_lag_uses_checkpoint_position() -> None:
    events = [
        build_stored_event(stream_id="s", stream_position=1, event_type="event.1", payload={}).model_copy(
            update={"global_position": 10}
        )
    ]
    fake_store = _FakeStore(events)
    projection = _FakeProjection("projection:test", [])
    daemon = ProjectionDaemon(cast(EventStore, fake_store), projections=[projection])

    import asyncio

    asyncio.run(daemon.run_once())
    lag_snapshot = asyncio.run(daemon.compute_lag("projection:test"))

    assert lag_snapshot.max_global_position == 10
    assert lag_snapshot.checkpoint_position == 10
    assert lag_snapshot.lag == 0
