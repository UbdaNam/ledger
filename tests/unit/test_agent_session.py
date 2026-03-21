from __future__ import annotations

import pytest

from src.aggregates.agent_session import (
    AgentSession,
)
from src.models.domain_event_types import (
    AGENT_CREDIT_ANALYSIS_COMPLETED,
    AGENT_SESSION_CONTEXT_LOADED,
)
from src.models.events import DomainError
from tests.fixtures.domain_events import build_stored_event


def test_replay_empty_stream_returns_initial_state() -> None:
    state = AgentSession.replay("session-100", [])

    assert state.session_id == "session-100"
    assert state.context_loaded is False
    assert state.credit_analysis_completed is False


def test_replay_context_then_completion_is_deterministic() -> None:
    stream_id = "agent-session:session-101"
    events = [
        build_stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=AGENT_SESSION_CONTEXT_LOADED,
            payload={"session_id": "session-101", "context_source": "initial-load"},
        ),
        build_stored_event(
            stream_id=stream_id,
            stream_position=2,
            event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
            payload={"session_id": "session-101", "application_id": "app-101", "decision": "approved"},
        ),
    ]

    state_a = AgentSession.replay("session-101", events)
    state_b = AgentSession.replay("session-101", events)

    assert state_a == state_b
    assert state_a.context_loaded is True
    assert state_a.credit_analysis_completed is True


def test_context_first_rule_rejects_completion_without_context() -> None:
    state = AgentSession.initial("session-102")

    with pytest.raises(DomainError, match="context must be loaded"):
        state.ensure_context_first_completion_allowed()


def test_duplicate_completion_is_rejected() -> None:
    state = AgentSession(session_id="session-103", context_loaded=True, credit_analysis_completed=True)

    with pytest.raises(DomainError, match="already recorded"):
        state.ensure_context_first_completion_allowed()
