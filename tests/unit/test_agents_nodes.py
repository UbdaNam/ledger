from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

import pytest

from src.agents.llm_client import BaseLLMClient
from src.agents.mcp_adapter import MCPAdapter
from src.agents.nodes import run_credit_node
from src.agents.state import create_execution_state


@dataclass
class FakeAdapter:
    result: dict[str, Any]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self.result


@dataclass
class FakeLLM(BaseLLMClient):
    confidence: float

    async def decide_next_action(self, *, stage_name: str, context: dict[str, Any]) -> Any:
        return type(
            "Decision",
            (),
            {
                "proposed_action": f"execute_{stage_name}",
                "confidence": self.confidence,
                "summary": "test",
            },
        )()


@pytest.mark.asyncio
async def test_credit_node_returns_tool_result_when_confident() -> None:
    state = create_execution_state(application_id="app-1", session_id="session-1", mode="start", initiated_by="test")
    result = await run_credit_node(
        state,
        cast(MCPAdapter, FakeAdapter({"ok": True, "tool_name": "record_credit_analysis"})),
        FakeLLM(0.9),
        min_confidence=0.5,
    )

    assert result.stage_name == "credit"
    assert result.status == "succeeded"
    assert result.ok is True


@pytest.mark.asyncio
async def test_credit_node_stops_when_low_confidence() -> None:
    state = create_execution_state(application_id="app-1", session_id="session-1", mode="start", initiated_by="test")
    result = await run_credit_node(
        state,
        cast(MCPAdapter, FakeAdapter({"ok": True})),
        FakeLLM(0.1),
        min_confidence=0.5,
    )

    assert result.status == "stopped"
    assert result.error_type == "insufficient_confidence"
    assert state.requires_reconciliation is True
