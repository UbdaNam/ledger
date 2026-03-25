from __future__ import annotations

import importlib.util
import importlib
from typing import Any

from src.agents.llm_client import BaseLLMClient
from src.agents.mcp_adapter import MCPAdapter
from src.agents.nodes import run_compliance_node, run_credit_node, run_decision_node, run_fraud_node
from src.agents.state import GraphExecutionState, StageExecutionResult, assert_non_authoritative_runtime_state


class AgentWorkflowGraph:
    stage_order = ("credit", "fraud", "compliance", "decision")

    def __init__(self, *, min_confidence: float = 0.55) -> None:
        self._min_confidence = min_confidence

    async def execute(
        self,
        *,
        state: GraphExecutionState,
        adapter: MCPAdapter,
        llm_client: BaseLLMClient,
    ) -> GraphExecutionState:
        assert_non_authoritative_runtime_state(state)

        if supports_langgraph_runtime():
            return await self._execute_with_langgraph(state=state, adapter=adapter, llm_client=llm_client)

        return await self._execute_sequential(state=state, adapter=adapter, llm_client=llm_client)

    async def _execute_sequential(
        self,
        *,
        state: GraphExecutionState,
        adapter: MCPAdapter,
        llm_client: BaseLLMClient,
    ) -> GraphExecutionState:
        assert_non_authoritative_runtime_state(state)

        for stage_name in self.stage_order:
            if state.is_terminal():
                break

            if stage_name == "credit":
                result = await run_credit_node(state, adapter, llm_client, min_confidence=self._min_confidence)
                state.add_stage_result(result)
            elif stage_name == "fraud":
                result = await run_fraud_node(state, adapter, llm_client, min_confidence=self._min_confidence)
                state.add_stage_result(result)
            elif stage_name == "compliance":
                result = await run_compliance_node(state, adapter, llm_client, min_confidence=self._min_confidence)
                state.add_stage_result(result)
            elif stage_name == "decision":
                results = await run_decision_node(state, adapter, llm_client, min_confidence=self._min_confidence)
                for item in results:
                    state.add_stage_result(item)

            last_result = state.stage_results[-1]
            if last_result.status in {"failed", "stopped"}:
                state.halt_reason = last_result.error_type or last_result.error_code or "execution_halted"
                break

        if not state.is_terminal() and all(result.ok for result in state.stage_results):
            completion = StageExecutionResult(
                stage_name="complete",
                status="succeeded",
                mcp_operation_type="runtime",
                mcp_operation_name="workflow_complete",
                ok=True,
                payload={"stage_count": len(state.stage_results)},
            )
            state.add_stage_result(completion)

        state.next_stage = None
        return state

    async def _execute_with_langgraph(
        self,
        *,
        state: GraphExecutionState,
        adapter: MCPAdapter,
        llm_client: BaseLLMClient,
    ) -> GraphExecutionState:
        graph_module = importlib.import_module("langgraph.graph")
        END = graph_module.END
        StateGraph = graph_module.StateGraph

        graph_state = StateGraph(dict)

        async def _credit(_: dict[str, Any]) -> dict[str, Any]:
            result = await run_credit_node(state, adapter, llm_client, min_confidence=self._min_confidence)
            state.add_stage_result(result)
            return {"halted": state.is_terminal()}

        async def _fraud(_: dict[str, Any]) -> dict[str, Any]:
            result = await run_fraud_node(state, adapter, llm_client, min_confidence=self._min_confidence)
            state.add_stage_result(result)
            return {"halted": state.is_terminal()}

        async def _compliance(_: dict[str, Any]) -> dict[str, Any]:
            result = await run_compliance_node(state, adapter, llm_client, min_confidence=self._min_confidence)
            state.add_stage_result(result)
            return {"halted": state.is_terminal()}

        async def _decision(_: dict[str, Any]) -> dict[str, Any]:
            for item in await run_decision_node(state, adapter, llm_client, min_confidence=self._min_confidence):
                state.add_stage_result(item)
            return {"halted": state.is_terminal()}

        graph_state.add_node("credit", _credit)
        graph_state.add_node("fraud", _fraud)
        graph_state.add_node("compliance", _compliance)
        graph_state.add_node("decision", _decision)

        graph_state.set_entry_point("credit")
        graph_state.add_edge("credit", "fraud")
        graph_state.add_edge("fraud", "compliance")
        graph_state.add_edge("compliance", "decision")
        graph_state.add_edge("decision", END)

        compiled = graph_state.compile()
        await compiled.ainvoke({})

        if not state.is_terminal() and all(result.ok for result in state.stage_results):
            completion = StageExecutionResult(
                stage_name="complete",
                status="succeeded",
                mcp_operation_type="runtime",
                mcp_operation_name="workflow_complete",
                ok=True,
                payload={"stage_count": len(state.stage_results)},
            )
            state.add_stage_result(completion)

        state.next_stage = None
        return state


def supports_langgraph_runtime() -> bool:
    return importlib.util.find_spec("langgraph") is not None


def describe_runtime_engine() -> str:
    return "langgraph" if supports_langgraph_runtime() else "sequential-fallback"
