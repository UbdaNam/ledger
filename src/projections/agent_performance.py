from __future__ import annotations

from dataclasses import dataclass

from src.event_store import EventStore
from src.models.domain_event_types import AGENT_CREDIT_ANALYSIS_COMPLETED, AGENT_SESSION_CONTEXT_LOADED
from src.models.events import CAUSATION_ID_KEY, CORRELATION_ID_KEY, DomainError, StoredEvent


@dataclass(frozen=True)
class AgentPerformancePatch:
    session_id: str
    context_loaded: bool | None = None
    credit_analysis_completed: bool | None = None
    model_version: str | None = None
    completion_increment: int = 0
    last_decision: str | None = None
    correlation_id: str | None = None
    causation_id: str | None = None
    global_position: int = 0


class AgentPerformanceProjection:
    projection_name = "projection:agent_performance"

    def map_event(self, event: StoredEvent) -> AgentPerformancePatch | None:
        correlation_id = str(event.metadata.get(CORRELATION_ID_KEY, "")).strip() or None
        causation_id = str(event.metadata.get(CAUSATION_ID_KEY, "")).strip() or None

        if event.event_type == AGENT_SESSION_CONTEXT_LOADED:
            session_id = str(event.payload.get("session_id", "")).strip()
            if not session_id:
                raise DomainError("agent.session_context_loaded missing session_id")
            model_version = str(event.payload.get("model_version", "")).strip() or None
            return AgentPerformancePatch(
                session_id=session_id,
                context_loaded=True,
                model_version=model_version,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == AGENT_CREDIT_ANALYSIS_COMPLETED:
            session_id = str(event.payload.get("session_id", "")).strip()
            if not session_id:
                raise DomainError("agent.credit_analysis_completed missing session_id")
            decision = str(event.payload.get("decision", "")).strip() or None
            model_version = str(event.payload.get("model_version", "")).strip() or None
            return AgentPerformancePatch(
                session_id=session_id,
                credit_analysis_completed=True,
                completion_increment=1,
                last_decision=decision,
                model_version=model_version,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        return None

    async def apply_event(self, event_store: EventStore, event: StoredEvent) -> bool:
        patch = self.map_event(event)
        if patch is None:
            return False

        has_context_loaded = patch.context_loaded is not None
        has_credit_analysis_completed = patch.credit_analysis_completed is not None

        await event_store.execute(
            """
            INSERT INTO agent_performance_projection (
                session_id,
                context_loaded,
                credit_analysis_completed,
                model_version,
                completion_count,
                last_decision,
                last_correlation_id,
                last_causation_id,
                last_event_global_position
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (session_id)
            DO UPDATE
            SET context_loaded = CASE
                    WHEN $10 THEN EXCLUDED.context_loaded
                    ELSE agent_performance_projection.context_loaded
                END,
                credit_analysis_completed = CASE
                    WHEN $11 THEN EXCLUDED.credit_analysis_completed
                    ELSE agent_performance_projection.credit_analysis_completed
                END,
                model_version = COALESCE(EXCLUDED.model_version, agent_performance_projection.model_version),
                completion_count = agent_performance_projection.completion_count + EXCLUDED.completion_count,
                last_decision = COALESCE(EXCLUDED.last_decision, agent_performance_projection.last_decision),
                last_correlation_id = COALESCE(
                    EXCLUDED.last_correlation_id,
                    agent_performance_projection.last_correlation_id
                ),
                last_causation_id = COALESCE(
                    EXCLUDED.last_causation_id,
                    agent_performance_projection.last_causation_id
                ),
                last_event_global_position = EXCLUDED.last_event_global_position
            WHERE agent_performance_projection.last_event_global_position < EXCLUDED.last_event_global_position
            """,
            patch.session_id,
            patch.context_loaded if patch.context_loaded is not None else False,
            patch.credit_analysis_completed if patch.credit_analysis_completed is not None else False,
            patch.model_version,
            patch.completion_increment,
            patch.last_decision,
            patch.correlation_id,
            patch.causation_id,
            patch.global_position,
            has_context_loaded,
            has_credit_analysis_completed,
        )
        return True

    async def reset(self, event_store: EventStore) -> None:
        await event_store.execute("TRUNCATE TABLE agent_performance_projection")
