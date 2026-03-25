from __future__ import annotations

from src.models.domain_event_types import AGENT_CREDIT_ANALYSIS_COMPLETED, AGENT_SESSION_CONTEXT_LOADED
from src.projections.agent_performance import AgentPerformanceProjection
from tests.fixtures.domain_events import build_stored_event


def test_agent_performance_maps_context_and_completion_events() -> None:
    projection = AgentPerformanceProjection()

    context_patch = projection.map_event(
        build_stored_event(
            stream_id="agent-session:s-1",
            stream_position=1,
            event_type=AGENT_SESSION_CONTEXT_LOADED,
            payload={"session_id": "s-1", "context_source": "test", "model_version": "credit-v1"},
        )
    )
    assert context_patch is not None
    assert context_patch.session_id == "s-1"
    assert context_patch.context_loaded is True
    assert context_patch.model_version == "credit-v1"

    completion_patch = projection.map_event(
        build_stored_event(
            stream_id="agent-session:s-1",
            stream_position=2,
            event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
            payload={
                "session_id": "s-1",
                "application_id": "app-1",
                "decision": "approved",
                "model_version": "credit-v1",
            },
        )
    )
    assert completion_patch is not None
    assert completion_patch.completion_increment == 1
    assert completion_patch.credit_analysis_completed is True
    assert completion_patch.last_decision == "approved"


def test_agent_performance_ignores_unknown_event() -> None:
    projection = AgentPerformanceProjection()
    patch = projection.map_event(
        build_stored_event(
            stream_id="agent-session:s-2",
            stream_position=1,
            event_type="unknown.event",
            payload={"session_id": "s-2"},
        )
    )
    assert patch is None
