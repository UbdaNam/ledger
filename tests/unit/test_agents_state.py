from __future__ import annotations

import pytest

from src.agents.state import assert_non_authoritative_runtime_state, create_execution_state


def test_create_execution_state_requires_identifiers() -> None:
    with pytest.raises(ValueError):
        create_execution_state(application_id="", session_id="s-1", mode="start", initiated_by="test")

    with pytest.raises(ValueError):
        create_execution_state(application_id="a-1", session_id="", mode="start", initiated_by="test")


def test_create_execution_state_initial_values() -> None:
    state = create_execution_state(
        application_id="a-1",
        session_id="s-1",
        mode="start",
        initiated_by="test",
    )

    assert state.application_id == "a-1"
    assert state.session_id == "s-1"
    assert state.mode == "start"
    assert state.next_stage == "bootstrap"
    assert state.stage_results == []


def test_assert_non_authoritative_runtime_state_rejects_append_authority() -> None:
    state = create_execution_state(
        application_id="a-1",
        session_id="s-1",
        mode="start",
        initiated_by="test",
    )
    state.resource_snapshots["event_store_append"] = {"disallowed": True}

    with pytest.raises(RuntimeError):
        assert_non_authoritative_runtime_state(state)
