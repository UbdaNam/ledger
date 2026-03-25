from __future__ import annotations

from uuid import uuid4

import pytest

from src.agents.runtime import AgentExecutionRuntime
from src.event_store import EventStore
from src.integrity.gas_town import NEEDS_RECONCILIATION
from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_resume_returns_reconciliation_required_for_partial_session() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        session_id = f"partial-session-{uuid4()}"
        application_id = f"partial-app-{uuid4()}"

        start_result = await server.call_tool(
            "start_agent_session",
            {"session_id": session_id, "context_source": "test", "model_version": "credit-v1"},
        )
        assert start_result["ok"] is True

        runtime = AgentExecutionRuntime(event_store=event_store, mcp_server=server)
        resumed = await runtime.resume(application_id=application_id, session_id=session_id, initiated_by="test")

        assert resumed["ok"] is False
        assert resumed["status"] == "reconciliation_required"
        assert resumed["reconstruction"]["status"] == NEEDS_RECONCILIATION
    finally:
        await event_store.close()
