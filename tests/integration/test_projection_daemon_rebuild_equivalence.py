from __future__ import annotations

import pytest

from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


async def _table_snapshot(event_store) -> dict[str, list[dict[str, object]]]:
    app_rows = await event_store.fetch(
        """
        SELECT application_id, submitted, credit_analysis_completed, last_credit_decision,
               compliance_status, compliance_ready, last_event_global_position
        FROM application_summary_projection
        ORDER BY application_id
        """
    )
    agent_rows = await event_store.fetch(
        """
        SELECT session_id, context_loaded, credit_analysis_completed, model_version,
               completion_count, last_decision, last_event_global_position
        FROM agent_performance_projection
        ORDER BY session_id
        """
    )
    audit_rows = await event_store.fetch(
        """
        SELECT view_id, application_id, audit_ledger_id, compliance_status, readiness_reason,
               audit_entry_count, latest_linked_stream_id, latest_linked_event_reference,
               last_event_global_position
        FROM compliance_audit_projection
        ORDER BY view_id
        """
    )

    return {
        "application_summary": [dict(row) for row in app_rows],
        "agent_performance": [dict(row) for row in agent_rows],
        "compliance_audit": [dict(row) for row in audit_rows],
    }


@pytest.mark.asyncio
async def test_projection_rebuild_equivalence_to_incremental() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        await seed_projection_history(event_store)

        daemon = ProjectionDaemon(event_store, batch_size=100)
        await daemon.run_until_caught_up()
        incremental_snapshot = await _table_snapshot(event_store)

        await daemon.rebuild_all()
        rebuilt_snapshot = await _table_snapshot(event_store)

        assert rebuilt_snapshot == incremental_snapshot
    finally:
        await event_store.close()
