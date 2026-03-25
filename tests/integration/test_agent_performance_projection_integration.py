from __future__ import annotations

import pytest

from src.projections.agent_performance import AgentPerformanceProjection
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_agent_performance_projection_builds_from_persisted_events() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        _, session_id, _ = await seed_projection_history(event_store)

        daemon = ProjectionDaemon(
            event_store,
            projections=[AgentPerformanceProjection()],
            batch_size=50,
        )
        await daemon.run_until_caught_up()

        row = await event_store.fetchrow(
            """
            SELECT
                session_id,
                context_loaded,
                credit_analysis_completed,
                model_version,
                completion_count,
                last_decision,
                last_correlation_id,
                last_causation_id,
                last_event_global_position
            FROM agent_performance_projection
            WHERE session_id = $1
            """,
            session_id,
        )

        assert row is not None
        assert bool(row["context_loaded"]) is True
        assert bool(row["credit_analysis_completed"]) is True
        assert str(row["model_version"]) == "credit-v1"
        assert int(row["completion_count"]) == 1
        assert str(row["last_decision"]) == "approved"
        assert int(row["last_event_global_position"]) > 0
        assert str(row["last_correlation_id"]).strip()
        assert str(row["last_causation_id"]).strip()
    finally:
        await event_store.close()
