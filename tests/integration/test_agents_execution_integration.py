from __future__ import annotations

from uuid import uuid4

import pytest

from src.agents.runtime import execute_agent_workflow
from src.mcp.server import LedgerMCPServer
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_agent_execution_creates_persisted_events_through_mcp() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"agent-exec-app-{uuid4()}"
        session_id = f"agent-exec-session-{uuid4()}"

        result = await execute_agent_workflow(
            event_store=event_store,
            mcp_server=server,
            application_id=application_id,
            session_id=session_id,
            initiated_by="integration-test",
        )

        assert result["runtime_path"] == "agents.runtime"
        assert result["runtime_engine"] in {"langgraph", "sequential-fallback"}
        assert result["ok"] is True

        daemon = ProjectionDaemon(event_store)
        await daemon.run_until_caught_up()

        app_view = await server.read_resource(f"ledger://applications/{application_id}")
        compliance_view = await server.read_resource(f"ledger://applications/{application_id}/compliance")
        session_view = await server.read_resource(f"ledger://agents/{session_id}/sessions/{session_id}")

        assert app_view["data"]["application_id"] == application_id
        assert compliance_view["data"]["application_id"] == application_id
        assert session_view["data"]["session_id"] == session_id

        loan_events = await event_store.load_stream(f"loan:{application_id}")
        compliance_events = await event_store.load_stream(f"compliance:{application_id}")
        audit_events = await event_store.load_stream(f"audit:{application_id}")

        assert len(loan_events) >= 2
        assert len(compliance_events) >= 3
        assert len(audit_events) >= 2
    finally:
        await event_store.close()
