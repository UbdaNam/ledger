from __future__ import annotations

import pytest

from src.aggregates.agent_session import AgentSession
from src.models.domain_event_types import AGENT_SESSION_CONTEXT_LOADED
from src.models.events import DomainError
from tests.fixtures.domain_events import build_stored_event


def test_replay_context_event_tracks_model_version() -> None:
    event = build_stored_event(
        stream_id="agent-session:s-1",
        stream_position=1,
        event_type=AGENT_SESSION_CONTEXT_LOADED,
        payload={"session_id": "s-1", "context_source": "unit", "model_version": "credit-v1"},
    )

    state = AgentSession.replay("s-1", [event])

    assert state.context_loaded is True
    assert state.context_model_version == "credit-v1"


def test_completion_guard_accepts_matching_model_version() -> None:
    state = AgentSession(
        session_id="s-2",
        context_loaded=True,
        credit_analysis_completed=False,
        context_model_version="credit-v2",
    )

    state.ensure_context_first_completion_allowed(expected_model_version="credit-v2")


def test_completion_guard_rejects_missing_expected_model_version() -> None:
    state = AgentSession(
        session_id="s-3",
        context_loaded=True,
        credit_analysis_completed=False,
        context_model_version="credit-v2",
    )

    with pytest.raises(DomainError, match="model_version must be provided"):
        state.ensure_context_first_completion_allowed()


def test_completion_guard_rejects_mismatched_model_version() -> None:
    state = AgentSession(
        session_id="s-4",
        context_loaded=True,
        credit_analysis_completed=False,
        context_model_version="credit-v2",
    )

    with pytest.raises(DomainError, match="model_version mismatch"):
        state.ensure_context_first_completion_allowed(expected_model_version="credit-v1")
