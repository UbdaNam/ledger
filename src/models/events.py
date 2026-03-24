from __future__ import annotations

from datetime import datetime
from typing import Any, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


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


VALID_COMPLIANCE_OUTCOMES = {"pass", "fail", "waived"}


class ComplianceRecordInitializedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    application_id: str

    @field_validator("application_id")
    @classmethod
    def validate_application_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("application_id must not be empty")
        return normalized


class ComplianceCheckRecordedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    application_id: str
    check_name: str
    outcome: str
    details: dict[str, Any] | None = None

    @field_validator("application_id", "check_name")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text field must not be empty")
        return normalized

    @field_validator("outcome")
    @classmethod
    def validate_outcome(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in VALID_COMPLIANCE_OUTCOMES:
            raise ValueError(f"outcome must be one of {sorted(VALID_COMPLIANCE_OUTCOMES)}")
        return normalized


class ComplianceReadinessMarkedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    application_id: str
    reason: str

    @field_validator("application_id", "reason")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text field must not be empty")
        return normalized


class AuditLedgerInitializedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_ledger_id: str

    @field_validator("audit_ledger_id")
    @classmethod
    def validate_audit_ledger_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("audit_ledger_id must not be empty")
        return normalized


class AuditEntryRecordedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_ledger_id: str
    action_type: str
    actor_type: str
    action_payload: dict[str, Any]
    linked_stream_id: str | None = None
    linked_event_reference: str | None = None

    @field_validator("audit_ledger_id", "action_type", "actor_type")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text field must not be empty")
        return normalized


class AuditLinkChainExtendedPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    audit_ledger_id: str
    linked_stream_id: str
    linked_event_reference: str

    @field_validator("audit_ledger_id", "linked_stream_id", "linked_event_reference")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text field must not be empty")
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


PayloadModelT = TypeVar("PayloadModelT", bound=BaseModel)


def parse_payload(model_type: type[PayloadModelT], payload: dict[str, Any], *, context: str) -> PayloadModelT:
    try:
        return model_type.model_validate(payload)
    except ValidationError as exc:
        raise DomainError(f"invalid payload for {context}: {exc}") from exc
