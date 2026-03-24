from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from src.models.domain_event_types import LOAN_APPLICATION_SUBMITTED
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


def build_base_event(*, event_type: str, payload: dict, metadata: dict | None = None) -> BaseEvent:
    return BaseEvent(
        event_type=event_type,
        event_version=1,
        payload=payload,
        metadata=metadata or {},
    )


def build_loan_submission_seed_event(*, application_id: str, applicant_id: str = "seed-applicant") -> BaseEvent:
    normalized_application_id = application_id.strip()
    if not normalized_application_id:
        raise RuntimeError("application_id must not be empty")

    return build_base_event(
        event_type=LOAN_APPLICATION_SUBMITTED,
        payload={
            "application_id": normalized_application_id,
            "applicant_id": applicant_id,
            "requested_amount": 1.0,
        },
    )
