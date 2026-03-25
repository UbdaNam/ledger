from __future__ import annotations

from uuid import uuid4

import pytest

from src.agents.runtime import AgentExecutionRuntime
from src.event_store import EventStore
from src.integrity.gas_town import NEEDS_RECONCILIATION
from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


class _NoopGraph:
    async def execute(self, **_: object) -> object:
        return object()


class _BootstrapFakeServer:
    async def call_tool(self, name: str, arguments: dict[str, object]) -> dict[str, object]:
        if name == "start_agent_session":
            return {
                "ok": False,
                "error_type": "precondition_failed",
                "error_code": "domain_rule_rejected",
                "message": "session already started",
            }
        if name == "submit_application":
            return {"ok": True, "tool_name": name}
        return {"ok": True, "tool_name": name}

    async def read_resource(self, uri: str) -> dict[str, object]:
        return {"ok": True, "uri": uri}


@pytest.mark.asyncio
async def test_execute_skips_start_session_when_precondition_failed() -> None:
    event_store = await create_connected_event_store()
    try:
        runtime = AgentExecutionRuntime(
            event_store=event_store,
            mcp_server=_BootstrapFakeServer(),  # type: ignore[arg-type]
            graph=_NoopGraph(),  # type: ignore[arg-type]
        )

        result = await runtime.execute(application_id="app-1", session_id="session-1", initiated_by="test")

        assert result["ok"] is True
        bootstrap_items = [
            item
            for item in result["execution"]["stage_results"]
            if item["stage_name"] == "bootstrap" and item["mcp_operation_name"] == "start_agent_session"
        ]
        assert bootstrap_items
        assert bootstrap_items[0]["status"] == "skipped"
        assert bootstrap_items[0]["ok"] is True
    finally:
        await event_store.close()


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
