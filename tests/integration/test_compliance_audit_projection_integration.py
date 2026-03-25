from __future__ import annotations

import pytest

from src.projections.compliance_audit import ComplianceAuditProjection
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_compliance_audit_projection_builds_from_persisted_events() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        application_id, _, ledger_id = await seed_projection_history(event_store)

        daemon = ProjectionDaemon(
            event_store,
            projections=[ComplianceAuditProjection()],
            batch_size=50,
        )
        await daemon.run_until_caught_up()

        compliance_row = await event_store.fetchrow(
            """
            SELECT view_id, application_id, compliance_status, readiness_reason
            FROM compliance_audit_projection
            WHERE view_id = $1
            """,
            f"app:{application_id}",
        )
        audit_row = await event_store.fetchrow(
            """
            SELECT
                view_id,
                audit_ledger_id,
                audit_entry_count,
                latest_linked_stream_id,
                latest_linked_event_reference,
                last_event_global_position
            FROM compliance_audit_projection
            WHERE view_id = $1
            """,
            f"audit:{ledger_id}",
        )

        assert compliance_row is not None
        assert str(compliance_row["application_id"]) == application_id
        assert str(compliance_row["compliance_status"]) == "ready"
        assert str(compliance_row["readiness_reason"]) == "all checks complete"

        assert audit_row is not None
        assert str(audit_row["audit_ledger_id"]) == ledger_id
        assert int(audit_row["audit_entry_count"]) == 1
        assert str(audit_row["latest_linked_stream_id"]) == f"compliance:{application_id}"
        assert str(audit_row["latest_linked_event_reference"]) == f"compliance:{application_id}#4"
        assert int(audit_row["last_event_global_position"]) > 0
    finally:
        await event_store.close()
