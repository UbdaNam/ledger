from __future__ import annotations

from typing import Any

from src.agents.graph import AgentWorkflowGraph, describe_runtime_engine
from src.agents.llm_client import BaseLLMClient, build_llm_client_from_env
from src.agents.mcp_adapter import MCPAdapter
from src.agents.state import GraphExecutionState, create_execution_state
from src.event_store import EventStore
from src.integrity.gas_town import NEEDS_RECONCILIATION, READY_TO_CONTINUE, reconstruct_agent_context
from src.mcp.server import LedgerMCPServer


class AgentExecutionRuntime:
    def __init__(
        self,
        *,
        event_store: EventStore,
        mcp_server: LedgerMCPServer,
        llm_client: BaseLLMClient | None = None,
        graph: AgentWorkflowGraph | None = None,
    ) -> None:
        self._event_store = event_store
        self._adapter = MCPAdapter(mcp_server)
        self._llm_client = llm_client or build_llm_client_from_env()
        self._graph = graph or AgentWorkflowGraph()

    async def execute(
        self,
        *,
        application_id: str,
        session_id: str,
        initiated_by: str = "api",
        mode: str = "start",
    ) -> dict[str, Any]:
        state = create_execution_state(
            application_id=application_id,
            session_id=session_id,
            mode=mode,
            initiated_by=initiated_by,
        )

        bootstrap_results = await self._bootstrap(state)
        for item in bootstrap_results:
            state.add_stage_result(item)
            if item.status == "failed":
                return self._finalize_payload(state)

        await self._graph.execute(state=state, adapter=self._adapter, llm_client=self._llm_client)
        return self._finalize_payload(state)

    async def resume(
        self,
        *,
        application_id: str,
        session_id: str,
        initiated_by: str = "api",
    ) -> dict[str, Any]:
        reconstructed = await reconstruct_agent_context(self._event_store, session_id)
        if reconstructed.status == NEEDS_RECONCILIATION:
            return {
                "ok": False,
                "runtime_path": "agents.runtime",
                "runtime_engine": describe_runtime_engine(),
                "application_id": application_id,
                "session_id": session_id,
                "status": "reconciliation_required",
                "reconstruction": {
                    "status": reconstructed.status,
                    "session_health_status": reconstructed.session_health_status,
                    "last_completed_action": reconstructed.last_completed_action,
                    "pending_work_items": list(reconstructed.pending_work_items),
                    "pending_work_reason": reconstructed.pending_work_reason,
                    "event_count": reconstructed.event_count,
                },
            }

        if reconstructed.status != READY_TO_CONTINUE:
            return {
                "ok": False,
                "runtime_path": "agents.runtime",
                "runtime_engine": describe_runtime_engine(),
                "application_id": application_id,
                "session_id": session_id,
                "status": "unsupported_resume_status",
                "reconstruction": {
                    "status": reconstructed.status,
                    "session_health_status": reconstructed.session_health_status,
                },
            }

        return await self.execute(
            application_id=application_id,
            session_id=session_id,
            initiated_by=initiated_by,
            mode="resume",
        )

    async def _bootstrap(self, state: GraphExecutionState) -> list[Any]:
        from src.agents.state import StageExecutionResult

        results: list[StageExecutionResult] = []

        start_result = await self._adapter.call_tool(
            "start_agent_session",
            {
                "session_id": state.session_id,
                "context_source": "langgraph-agent-runtime",
                "model_version": "credit-v1",
                "correlation_id": state.correlation_id,
            },
        )
        start_status = "succeeded" if start_result.get("ok") else "failed"
        if start_result.get("error_type") == "precondition_failed":
            start_status = "skipped"
        results.append(
            StageExecutionResult(
                stage_name="bootstrap",
                status=start_status,
                mcp_operation_type="tool",
                mcp_operation_name="start_agent_session",
                ok=bool(start_result.get("ok")) or start_status == "skipped",
                payload=start_result,
                error_type=start_result.get("error_type"),
                error_code=start_result.get("error_code"),
            )
        )
        if not start_result.get("ok") and start_status != "skipped":
            return results

        submit_result = await self._adapter.call_tool(
            "submit_application",
            {
                "application_id": state.application_id,
                "applicant_id": "langgraph-applicant",
                "requested_amount": 15000.0,
                "correlation_id": state.correlation_id,
            },
        )
        submit_status = "succeeded" if submit_result.get("ok") else "failed"
        if submit_result.get("error_type") == "precondition_failed":
            submit_status = "skipped"

        results.append(
            StageExecutionResult(
                stage_name="bootstrap",
                status=submit_status,
                mcp_operation_type="tool",
                mcp_operation_name="submit_application",
                ok=bool(submit_result.get("ok")) or submit_status == "skipped",
                payload=submit_result,
                error_type=submit_result.get("error_type"),
                error_code=submit_result.get("error_code"),
            )
        )
        return results

    def _finalize_payload(self, state: GraphExecutionState) -> dict[str, Any]:
        final_ok = not state.requires_reconciliation and all(item.ok for item in state.stage_results)
        status = "completed" if final_ok else "stopped"
        if state.requires_reconciliation:
            status = "reconciliation_required"

        return {
            "ok": final_ok,
            "runtime_path": "agents.runtime",
            "runtime_engine": describe_runtime_engine(),
            "status": status,
            "application_id": state.application_id,
            "session_id": state.session_id,
            "mode": state.mode,
            "execution": state.to_dict(),
        }


async def execute_agent_workflow(
    *,
    event_store: EventStore,
    mcp_server: LedgerMCPServer,
    application_id: str,
    session_id: str,
    initiated_by: str = "api",
) -> dict[str, Any]:
    runtime = AgentExecutionRuntime(event_store=event_store, mcp_server=mcp_server)
    return await runtime.execute(
        application_id=application_id,
        session_id=session_id,
        initiated_by=initiated_by,
    )


async def resume_agent_workflow(
    *,
    event_store: EventStore,
    mcp_server: LedgerMCPServer,
    application_id: str,
    session_id: str,
    initiated_by: str = "api",
) -> dict[str, Any]:
    runtime = AgentExecutionRuntime(event_store=event_store, mcp_server=mcp_server)
    return await runtime.resume(
        application_id=application_id,
        session_id=session_id,
        initiated_by=initiated_by,
    )
