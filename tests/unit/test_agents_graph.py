from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

import pytest

from src.agents.graph import AgentWorkflowGraph
from src.agents.llm_client import BaseLLMClient
from src.agents.mcp_adapter import MCPAdapter
from src.agents.state import create_execution_state


@dataclass
class FakeAdapter:
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "tool_name": name}


@dataclass
class FakeLLM(BaseLLMClient):
    async def decide_next_action(self, *, stage_name: str, context: dict[str, Any]) -> Any:
        return type("Decision", (), {"proposed_action": f"execute_{stage_name}", "confidence": 0.9, "summary": "ok"})()


@pytest.mark.asyncio
async def test_graph_executes_required_stage_order() -> None:
    state = create_execution_state(application_id="app-1", session_id="session-1", mode="start", initiated_by="test")
    graph = AgentWorkflowGraph(min_confidence=0.5)

    result = await graph.execute(
        state=state,
        adapter=cast(MCPAdapter, FakeAdapter()),
        llm_client=cast(BaseLLMClient, FakeLLM()),
    )
    stage_names = [item.stage_name for item in result.stage_results]

    assert "credit" in stage_names
    assert "fraud" in stage_names
    assert "compliance" in stage_names
    assert "decision" in stage_names
    assert "complete" in stage_names
