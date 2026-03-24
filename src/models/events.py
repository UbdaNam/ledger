from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DomainError(Exception):
    """Base domain error for expected event-store failures."""


CORRELATION_ID_KEY = "correlation_id"
CAUSATION_ID_KEY = "causation_id"


class OptimisticConcurrencyError(DomainError):
    """Raised when expected stream version does not match persisted version."""

    def __init__(self, stream_id: str, expected_version: int, actual_version: int) -> None:
        self.stream_id = stream_id
        self.expected_version = expected_version
        self.actual_version = actual_version
        super().__init__(
            f"Optimistic concurrency check failed for stream '{stream_id}': "
            f"expected_version={expected_version}, actual_version={actual_version}"
        )


class BaseEvent(BaseModel):
    """Input event before persistence."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_type: str
    event_version: int = Field(ge=1)
    payload: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("event_type must not be empty")
        return normalized


class StoredEvent(BaseModel):
    """Persisted immutable event row."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: UUID
    stream_id: str
    stream_position: int = Field(ge=1)
    global_position: int = Field(ge=1)
    event_type: str
    event_version: int = Field(ge=1)
    payload: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)
    recorded_at: datetime

    @field_validator("stream_id", "event_type")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text field must not be empty")
        return normalized


class StreamMetadata(BaseModel):
    """Persisted stream metadata state."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    stream_id: str
    current_version: int = Field(ge=0)
    is_archived: bool
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None = None

    @field_validator("stream_id")
    @classmethod
    def validate_stream_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("stream_id must not be empty")
        return normalized


def normalize_trace_metadata(
    metadata: dict[str, Any] | None,
    *,
    default_correlation_id: str,
    default_causation_id: str,
) -> dict[str, Any]:
    normalized_metadata: dict[str, Any] = dict(metadata or {})

    correlation = str(normalized_metadata.get(CORRELATION_ID_KEY, default_correlation_id)).strip()
    causation = str(normalized_metadata.get(CAUSATION_ID_KEY, default_causation_id)).strip()

    if not correlation:
        raise DomainError("correlation_id must not be empty")
    if not causation:
        raise DomainError("causation_id must not be empty")

    normalized_metadata[CORRELATION_ID_KEY] = correlation
    normalized_metadata[CAUSATION_ID_KEY] = causation
    return normalized_metadata
