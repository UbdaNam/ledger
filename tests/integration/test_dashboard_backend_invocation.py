from __future__ import annotations

from uuid import uuid4

import pytest

from src.dashboard.data_access import DashboardDataAccess
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import resolve_database_url


@pytest.mark.asyncio
async def test_dashboard_initialize_sample_uses_real_backend_tools() -> None:
    adapter = await DashboardDataAccess.create_async(dsn=resolve_database_url())
    try:
        application_id = f"dashboard-init-{uuid4()}"
        session_id = f"dashboard-session-{uuid4()}"

        result = await adapter.initialize_sample_application_async(
            application_id=application_id,
            session_id=session_id,
            requested_amount=12500.0,
        )

        assert result["ok"] is True

        daemon = ProjectionDaemon(adapter.event_store)
        await daemon.run_until_caught_up()

        application_view = await adapter.mcp.read_resource(f"ledger://applications/{application_id}")
        session_view = await adapter.mcp.read_resource(f"ledger://agents/{session_id}/sessions/{session_id}")

        assert application_view["data"]["application_id"] == application_id
        assert session_view["data"]["session_id"] == session_id
    finally:
        await adapter.close_async()
