from __future__ import annotations

import pytest

from src.models.domain_event_types import AGENT_CREDIT_ANALYSIS_COMPLETED, AGENT_SESSION_CONTEXT_LOADED
from src.models.events import DomainError
from src.upcasting.registry import UpcastTransition, UpcasterRegistry
from src.upcasting.upcasters import (
    upcast_agent_credit_analysis_completed_v1_to_v2,
    upcast_agent_session_context_loaded_v1_to_v2,
)
from tests.fixtures.domain_events import build_stored_event


def test_registry_register_and_apply_transition() -> None:
    registry = UpcasterRegistry()

    def to_v2(event):
        payload = dict(event.payload)
        payload["added"] = "v2"
        return event.model_copy(update={"event_version": 2, "payload": payload})

    registry.register(
        UpcastTransition(
            event_type=AGENT_SESSION_CONTEXT_LOADED,
            from_version=1,
            to_version=2,
            transform=to_v2,
        )
    )

    legacy = build_stored_event(
        stream_id="agent-session:s-up-1",
        stream_position=1,
        event_type=AGENT_SESSION_CONTEXT_LOADED,
        payload={"session_id": "s-up-1"},
    )

    upgraded = registry.apply_to_current(legacy)

    assert upgraded.event_version == 2
    assert upgraded.payload["added"] == "v2"


def test_registry_rejects_duplicate_transition() -> None:
    registry = UpcasterRegistry()

    transition = UpcastTransition(
        event_type=AGENT_SESSION_CONTEXT_LOADED,
        from_version=1,
        to_version=2,
        transform=lambda event: event.model_copy(update={"event_version": 2}),
    )
    registry.register(transition)

    with pytest.raises(DomainError, match="duplicate upcast transition"):
        registry.register(transition)


def test_registry_missing_transition_is_explicit_error() -> None:
    registry = UpcasterRegistry()

    legacy = build_stored_event(
        stream_id="agent-session:s-up-2",
        stream_position=1,
        event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
        payload={"session_id": "s-up-2", "application_id": "app-1", "decision": "approved"},
    )

    with pytest.raises(DomainError, match="missing upcaster"):
        registry.apply_to_version(legacy, target_version=2)


def test_agent_session_context_upcaster_uses_conservative_null_inference() -> None:
    legacy = build_stored_event(
        stream_id="agent-session:s-up-3",
        stream_position=1,
        event_type=AGENT_SESSION_CONTEXT_LOADED,
        payload={"session_id": "s-up-3", "context_source": "legacy"},
    )

    upgraded = upcast_agent_session_context_loaded_v1_to_v2(legacy)

    assert upgraded.event_version == 2
    assert upgraded.payload["model_version"] is None
    upcasting_meta = upgraded.metadata.get("upcasting", {})
    assert upcasting_meta


def test_agent_credit_upcaster_is_deterministic() -> None:
    legacy = build_stored_event(
        stream_id="agent-session:s-up-4",
        stream_position=2,
        event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
        payload={"session_id": "s-up-4", "application_id": "app-4", "decision": "approved"},
    )

    first = upcast_agent_credit_analysis_completed_v1_to_v2(legacy)
    second = upcast_agent_credit_analysis_completed_v1_to_v2(legacy)

    assert first == second
