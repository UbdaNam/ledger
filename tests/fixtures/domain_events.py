from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from src.models.events import BaseEvent, StoredEvent


def build_stored_event(*, stream_id: str, stream_position: int, event_type: str, payload: dict) -> StoredEvent:
    return StoredEvent(
        event_id=uuid4(),
        stream_id=stream_id,
        stream_position=stream_position,
        global_position=stream_position,
        event_type=event_type,
        event_version=1,
        payload=payload,
        metadata={},
        recorded_at=datetime.now(timezone.utc),
    )


def build_base_event(*, event_type: str, payload: dict) -> BaseEvent:
    return BaseEvent(
        event_type=event_type,
        event_version=1,
        payload=payload,
        metadata={},
    )
