from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from src.aggregates.agent_session import (
    AGENT_CREDIT_ANALYSIS_COMPLETED,
    AGENT_SESSION_CONTEXT_LOADED,
    AgentSession,
)
from src.models.events import DomainError, StoredEvent


def _stored_event(*, stream_id: str, stream_position: int, event_type: str, payload: dict) -> StoredEvent:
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


def test_replay_empty_stream_returns_initial_state() -> None:
    state = AgentSession.replay("session-100", [])

    assert state.session_id == "session-100"
    assert state.context_loaded is False
    assert state.credit_analysis_completed is False


def test_replay_context_then_completion_is_deterministic() -> None:
    stream_id = "agent-session:session-101"
    events = [
        _stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=AGENT_SESSION_CONTEXT_LOADED,
            payload={"session_id": "session-101", "context_source": "initial-load"},
        ),
        _stored_event(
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
