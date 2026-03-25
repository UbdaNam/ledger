from __future__ import annotations

from copy import deepcopy
from typing import Any

from src.models.domain_event_types import AGENT_CREDIT_ANALYSIS_COMPLETED, AGENT_SESSION_CONTEXT_LOADED, LOAN_CREDIT_ANALYSIS_COMPLETED
from src.models.events import StoredEvent
from src.upcasting.registry import UpcastTransition, UpcasterRegistry


def _append_inference_notes(
    metadata: dict[str, Any],
    *,
    from_version: int,
    to_version: int,
    notes: list[str],
) -> dict[str, Any]:
    next_metadata = deepcopy(metadata)
    upcasting_meta = next_metadata.get("upcasting")
    if not isinstance(upcasting_meta, dict):
        upcasting_meta = {}

    applied = upcasting_meta.get("applied")
    if not isinstance(applied, list):
        applied = []

    applied.append(
        {
            "from_version": from_version,
            "to_version": to_version,
            "inference_notes": list(notes),
        }
    )
    upcasting_meta["applied"] = applied
    next_metadata["upcasting"] = upcasting_meta
    return next_metadata


def upcast_agent_session_context_loaded_v1_to_v2(event: StoredEvent) -> StoredEvent:
    payload = deepcopy(event.payload)
    inference_notes: list[str] = []

    if "model_version" not in payload:
        payload["model_version"] = None
        inference_notes.append("model_version unavailable in v1 payload; set to null")

    metadata = _append_inference_notes(
        event.metadata,
        from_version=1,
        to_version=2,
        notes=inference_notes,
    )
    return event.model_copy(update={"event_version": 2, "payload": payload, "metadata": metadata})


def upcast_agent_credit_analysis_completed_v1_to_v2(event: StoredEvent) -> StoredEvent:
    payload = deepcopy(event.payload)
    inference_notes: list[str] = []

    if "model_version" not in payload:
        payload["model_version"] = None
        inference_notes.append("model_version unavailable in v1 payload; set to null")

    metadata = _append_inference_notes(
        event.metadata,
        from_version=1,
        to_version=2,
        notes=inference_notes,
    )
    return event.model_copy(update={"event_version": 2, "payload": payload, "metadata": metadata})


def upcast_loan_credit_analysis_completed_v1_to_v2(event: StoredEvent) -> StoredEvent:
    payload = deepcopy(event.payload)
    inference_notes: list[str] = []

    if "risk_level" not in payload:
        payload["risk_level"] = None
        inference_notes.append("risk_level not deterministically inferable from v1 payload; set to null")

    metadata = _append_inference_notes(
        event.metadata,
        from_version=1,
        to_version=2,
        notes=inference_notes,
    )
    return event.model_copy(update={"event_version": 2, "payload": payload, "metadata": metadata})


def default_transitions() -> list[UpcastTransition]:
    return [
        UpcastTransition(
            event_type=AGENT_SESSION_CONTEXT_LOADED,
            from_version=1,
            to_version=2,
            transform=upcast_agent_session_context_loaded_v1_to_v2,
        ),
        UpcastTransition(
            event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
            from_version=1,
            to_version=2,
            transform=upcast_agent_credit_analysis_completed_v1_to_v2,
        ),
        UpcastTransition(
            event_type=LOAN_CREDIT_ANALYSIS_COMPLETED,
            from_version=1,
            to_version=2,
            transform=upcast_loan_credit_analysis_completed_v1_to_v2,
        ),
    ]


def build_default_registry() -> UpcasterRegistry:
    registry = UpcasterRegistry()
    registry.register_many(default_transitions())
    return registry
