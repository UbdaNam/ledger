from __future__ import annotations

from src.event_store import EventStore
from src.models.domain_event_types import AGENT_CREDIT_ANALYSIS_COMPLETED, AGENT_SESSION_CONTEXT_LOADED
from src.models.events import BaseEvent


async def clear_event_history(event_store: EventStore) -> None:
    await event_store.execute(
        """
        TRUNCATE TABLE
            outbox,
            events,
            event_streams,
            projection_checkpoints,
            application_summary_projection,
            agent_performance_projection,
            compliance_audit_projection
        RESTART IDENTITY CASCADE
        """
    )


async def seed_legacy_agent_session(event_store: EventStore, *, session_id: str, include_completion: bool) -> None:
    stream_id = f"agent-session:{session_id}"
    await event_store.append(
        stream_id=stream_id,
        expected_version=0,
        events=[
            BaseEvent(
                event_type=AGENT_SESSION_CONTEXT_LOADED,
                event_version=1,
                payload={"session_id": session_id, "context_source": "legacy-seed"},
                metadata={},
            )
        ],
    )

    if include_completion:
        await event_store.append(
            stream_id=stream_id,
            expected_version=1,
            events=[
                BaseEvent(
                    event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
                    event_version=1,
                    payload={
                        "session_id": session_id,
                        "application_id": f"app-{session_id}",
                        "decision": "approved",
                    },
                    metadata={},
                )
            ],
        )
