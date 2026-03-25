from __future__ import annotations

import pytest

from src.dashboard.data_access import DashboardDataAccess


class FakeEventStore:
    async def connect(self) -> None:
        return None

    async def close(self) -> None:
        return None


class FakeMCPServer:
    async def call_tool(self, name: str, arguments: dict) -> dict:
        return {"ok": True}

    async def read_resource(self, uri: str) -> dict:
        return {"ok": True, "data": {}}


@pytest.mark.asyncio
async def test_dashboard_workflow_uses_runtime_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._event_store = FakeEventStore()
    adapter._mcp = FakeMCPServer()

    async def _fake_execute_agent_workflow(**_: object) -> dict:
        return {"ok": True, "runtime_path": "agents.runtime", "status": "completed"}

    monkeypatch.setattr("src.dashboard.data_access.execute_agent_workflow", _fake_execute_agent_workflow)

    result = await adapter.run_workflow_async(application_id="a-1", session_id="s-1")
    assert result["runtime_path"] == "agents.runtime"
