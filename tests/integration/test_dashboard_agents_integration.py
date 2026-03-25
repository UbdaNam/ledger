from __future__ import annotations

from uuid import uuid4

import pytest

from src.dashboard.data_access import DashboardDataAccess
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import resolve_database_url


@pytest.mark.asyncio
async def test_dashboard_run_workflow_routes_to_agents_runtime() -> None:
    adapter = await DashboardDataAccess.create_async(dsn=resolve_database_url())
    try:
        application_id = f"dash-agent-app-{uuid4()}"
        session_id = f"dash-agent-session-{uuid4()}"

        result = await adapter.run_workflow_async(application_id=application_id, session_id=session_id)

        assert result["runtime_path"] == "agents.runtime"
        assert result["runtime_engine"] in {"langgraph", "sequential-fallback"}

        daemon = ProjectionDaemon(adapter.event_store)
        await daemon.run_until_caught_up()
        app_view = await adapter.mcp.read_resource(f"ledger://applications/{application_id}")
        assert app_view["data"]["application_id"] == application_id
    finally:
        await adapter.close_async()


@pytest.mark.asyncio
async def test_dashboard_resume_reports_reconciliation_for_unsafe_partial_state() -> None:
    adapter = await DashboardDataAccess.create_async(dsn=resolve_database_url())
    try:
        application_id = f"dash-resume-app-{uuid4()}"
        session_id = f"dash-resume-session-{uuid4()}"

        start = await adapter.mcp.call_tool(
            "start_agent_session",
            {"session_id": session_id, "context_source": "dashboard-test", "model_version": "credit-v1"},
        )
        assert start["ok"] is True

        resumed = await adapter.restart_or_resume_async(application_id=application_id, session_id=session_id)

        assert resumed["runtime_path"] == "agents.runtime"
        assert resumed["status"] == "reconciliation_required"
    finally:
        await adapter.close_async()
