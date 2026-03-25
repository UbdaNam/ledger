from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from src.models.events import DomainError
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.mcp_lifecycle import run_mcp_lifecycle
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_projection_resources_fail_during_lag_then_succeed_after_catchup() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-lag-{uuid4()}"
        session_id = f"mcp-lag-session-{uuid4()}"

        lifecycle_results = await run_mcp_lifecycle(server, application_id=application_id, session_id=session_id)
        assert all(result["ok"] for result in lifecycle_results)

        with pytest.raises(DomainError, match="application projection not found"):
            await server.read_resource(f"ledger://applications/{application_id}")

        audit_resource = await server.read_resource(f"ledger://applications/{application_id}/audit-trail")
        assert audit_resource["loaded_from"] == "stream_exception"
        assert len(audit_resource["data"]["events"]) >= 1

        daemon = ProjectionDaemon(event_store)
        await daemon.run_until_caught_up()

        app_resource = await server.read_resource(f"ledger://applications/{application_id}")
        assert app_resource["loaded_from"] == "projection"
        assert app_resource["data"]["application_id"] == application_id
    finally:
        await event_store.close()
