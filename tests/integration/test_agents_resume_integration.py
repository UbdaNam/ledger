from __future__ import annotations

from uuid import uuid4

import pytest

from src.agents.runtime import execute_agent_workflow, resume_agent_workflow
from src.integrity.gas_town import NEEDS_RECONCILIATION
from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_resume_returns_reconciliation_for_partial_history() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        session_id = f"resume-partial-session-{uuid4()}"
        application_id = f"resume-partial-app-{uuid4()}"

        start = await server.call_tool(
            "start_agent_session",
            {"session_id": session_id, "context_source": "integration-test", "model_version": "credit-v1"},
        )
        assert start["ok"] is True

        resumed = await resume_agent_workflow(
            event_store=event_store,
            mcp_server=server,
            application_id=application_id,
            session_id=session_id,
            initiated_by="integration-test",
        )

        assert resumed["ok"] is False
        assert resumed["status"] == "reconciliation_required"
        assert resumed["reconstruction"]["status"] == NEEDS_RECONCILIATION
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_resume_runs_for_ready_to_continue_session() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"resume-ready-app-{uuid4()}"
        session_id = f"resume-ready-session-{uuid4()}"

        executed = await execute_agent_workflow(
            event_store=event_store,
            mcp_server=server,
            application_id=application_id,
            session_id=session_id,
            initiated_by="integration-test",
        )
        assert executed["ok"] is True

        resumed = await resume_agent_workflow(
            event_store=event_store,
            mcp_server=server,
            application_id=application_id,
            session_id=session_id,
            initiated_by="integration-test",
        )

        assert resumed["runtime_path"] == "agents.runtime"
        assert resumed["status"] in {"completed", "stopped"}
    finally:
        await event_store.close()
