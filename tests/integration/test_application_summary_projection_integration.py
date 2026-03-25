from __future__ import annotations

import pytest

from src.projections.application_summary import ApplicationSummaryProjection
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_application_summary_projection_builds_from_persisted_events() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        application_id, _, _ = await seed_projection_history(event_store)

        daemon = ProjectionDaemon(
            event_store,
            projections=[ApplicationSummaryProjection()],
            batch_size=50,
        )
        await daemon.run_until_caught_up()

        row = await event_store.fetchrow(
            """
            SELECT
                application_id,
                submitted,
                credit_analysis_completed,
                compliance_status,
                compliance_ready,
                last_correlation_id,
                last_causation_id,
                last_event_global_position
            FROM application_summary_projection
            WHERE application_id = $1
            """,
            application_id,
        )

        assert row is not None
        assert bool(row["submitted"]) is True
        assert bool(row["credit_analysis_completed"]) is False
        assert str(row["compliance_status"]) == "ready"
        assert bool(row["compliance_ready"]) is True
        assert int(row["last_event_global_position"]) > 0
        assert str(row["last_correlation_id"]).strip()
        assert str(row["last_causation_id"]).strip()
    finally:
        await event_store.close()
