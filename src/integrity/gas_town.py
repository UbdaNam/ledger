from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.aggregates.agent_session import AgentSession
from src.event_store import EventStore
from src.models.domain_event_types import AGENT_CREDIT_ANALYSIS_COMPLETED, AGENT_SESSION_CONTEXT_LOADED
from src.models.events import StoredEvent

READY_TO_CONTINUE = "READY_TO_CONTINUE"
NEEDS_RECONCILIATION = "NEEDS_RECONCILIATION"


@dataclass(frozen=True)
class ReconstructedAgentContext:
    session_id: str
    status: str
    session_health_status: str
    last_completed_action: str | None
    pending_work_items: tuple[str, ...]
    pending_work_reason: str | None
    history_summary: dict[str, Any]
    critical_recent_events: tuple[dict[str, Any], ...]
    event_count: int



def _event_snapshot(event: StoredEvent) -> dict[str, Any]:
    return {
        "event_id": str(event.event_id),
        "event_type": event.event_type,
        "event_version": event.event_version,
        "stream_position": event.stream_position,
        "global_position": event.global_position,
        "payload": event.payload,
        "metadata": event.metadata,
        "recorded_at": event.recorded_at.isoformat(),
    }


def _summarize_history(events: list[StoredEvent], *, critical_tail_size: int) -> tuple[dict[str, Any], tuple[dict[str, Any], ...]]:
    event_type_counts: dict[str, int] = {}
    for event in events:
        event_type_counts[event.event_type] = event_type_counts.get(event.event_type, 0) + 1

    lifecycle_transitions: list[str] = []
    context_loaded_position: int | None = None
    completion_position: int | None = None

    for event in events:
        if event.event_type == AGENT_SESSION_CONTEXT_LOADED:
            lifecycle_transitions.append("context_loaded")
            context_loaded_position = event.stream_position
        elif event.event_type == AGENT_CREDIT_ANALYSIS_COMPLETED:
            lifecycle_transitions.append("credit_analysis_completed")
            completion_position = event.stream_position

    summary: dict[str, Any] = {
        "event_type_counts": event_type_counts,
        "lifecycle_transitions": lifecycle_transitions,
        "context_loaded_position": context_loaded_position,
        "completion_position": completion_position,
        "older_event_count": max(len(events) - critical_tail_size, 0),
    }

    critical_recent = tuple(_event_snapshot(event) for event in events[-critical_tail_size:])
    return summary, critical_recent


async def reconstruct_agent_context(
    event_store: EventStore,
    session_id: str,
    *,
    critical_tail_size: int = 5,
) -> ReconstructedAgentContext:
    normalized_session_id = session_id.strip()
    if not normalized_session_id:
        raise ValueError("session_id must not be empty")

    stream_id = f"agent-session:{normalized_session_id}"
    events = await event_store.load_stream(stream_id)
    aggregate = AgentSession.replay(normalized_session_id, events)

    history_summary, critical_recent_events = _summarize_history(events, critical_tail_size=critical_tail_size)

    last_completed_action: str | None = None
    pending_items: list[str] = []
    pending_reason: str | None = None
    status = READY_TO_CONTINUE
    health_status = "healthy"

    if aggregate.credit_analysis_completed:
        last_completed_action = "credit_analysis_completed"
    elif aggregate.context_loaded:
        last_completed_action = "context_loaded"
        pending_items.append("credit_analysis_completion")
        pending_reason = "session context is loaded but credit analysis completion is missing"
        status = NEEDS_RECONCILIATION
        health_status = "degraded"
    else:
        pending_items.append("session_context_load")
        pending_reason = "session has not established context"
        status = NEEDS_RECONCILIATION
        health_status = "degraded"

    return ReconstructedAgentContext(
        session_id=normalized_session_id,
        status=status,
        session_health_status=health_status,
        last_completed_action=last_completed_action,
        pending_work_items=tuple(pending_items),
        pending_work_reason=pending_reason,
        history_summary=history_summary,
        critical_recent_events=critical_recent_events,
        event_count=len(events),
    )
