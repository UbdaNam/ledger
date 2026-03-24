from __future__ import annotations

from typing import Any

from src.models.events import CAUSATION_ID_KEY, CORRELATION_ID_KEY, DomainError, normalize_trace_metadata


def normalize_command_trace_metadata(
    *,
    command_id: str,
    correlation_id: str | None,
    causation_id: str | None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_command_id = command_id.strip()
    if not normalized_command_id:
        raise DomainError("command_id must not be empty")

    combined_metadata = dict(metadata or {})
    return normalize_trace_metadata(
        combined_metadata,
        default_correlation_id=(correlation_id or normalized_command_id),
        default_causation_id=(causation_id or normalized_command_id),
    )


def require_trace_anchor(
    metadata: dict[str, Any],
    *,
    linked_stream_id: str | None = None,
    linked_event_reference: str | None = None,
) -> None:
    correlation_id = str(metadata.get(CORRELATION_ID_KEY, "")).strip()
    causation_id = str(metadata.get(CAUSATION_ID_KEY, "")).strip()

    normalized_linked_stream_id = linked_stream_id.strip() if linked_stream_id else ""
    normalized_linked_event_reference = linked_event_reference.strip() if linked_event_reference else ""

    has_trace_metadata = bool(correlation_id or causation_id)
    has_explicit_link = bool(normalized_linked_stream_id and normalized_linked_event_reference)

    if not has_trace_metadata and not has_explicit_link:
        raise DomainError(
            "audit entry requires correlation_id/causation_id or explicit linked_stream_id + linked_event_reference"
        )
