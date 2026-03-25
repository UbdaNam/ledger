from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.mcp_lifecycle import run_mcp_lifecycle
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_resources_load_projection_views_after_daemon_catchup() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-resource-{uuid4()}"
        session_id = f"mcp-resource-session-{uuid4()}"

        results = await run_mcp_lifecycle(server, application_id=application_id, session_id=session_id)
        assert all(result["ok"] for result in results)

        daemon = ProjectionDaemon(event_store)
        await daemon.run_until_caught_up()

        app_resource = await server.read_resource(f"ledger://applications/{application_id}")
        compliance_resource = await server.read_resource(f"ledger://applications/{application_id}/compliance")
        health_resource = await server.read_resource("ledger://ledger/health")

        assert app_resource["loaded_from"] == "projection"
        assert app_resource["resource_type"] == "application_summary"
        assert app_resource["data"]["application_id"] == application_id

        assert compliance_resource["loaded_from"] == "projection"
        assert compliance_resource["resource_type"] == "application_compliance"
        assert compliance_resource["data"]["application_id"] == application_id

        assert health_resource["loaded_from"] == "projection"
        assert health_resource["resource_type"] == "ledger_health"
        assert "projection_lags" in health_resource["data"]
    finally:
        await event_store.close()
