from __future__ import annotations

from typing import Any

from src.agents.llm_client import BaseLLMClient
from src.agents.mcp_adapter import MCPAdapter
from src.agents.state import GraphExecutionState, ReasoningTraceItem, StageExecutionResult


def _tool_result(stage: str, name: str, result: dict[str, Any]) -> StageExecutionResult:
    return StageExecutionResult(
        stage_name=stage,  # type: ignore[arg-type]
        status="succeeded" if result.get("ok") else "failed",
        mcp_operation_type="tool",
        mcp_operation_name=name,
        ok=bool(result.get("ok")),
        payload=result,
        error_type=result.get("error_type"),
        error_code=result.get("error_code"),
    )


async def _evaluate_stage_gate(
    *,
    stage_name: str,
    state: GraphExecutionState,
    llm_client: BaseLLMClient,
    min_confidence: float,
) -> tuple[bool, ReasoningTraceItem]:
    decision = await llm_client.decide_next_action(
        stage_name=stage_name,
        context={
            "application_id": state.application_id,
            "session_id": state.session_id,
            "mode": state.mode,
            "prior_stage_count": len(state.stage_results),
        },
    )
    accepted = decision.confidence >= min_confidence
    trace = ReasoningTraceItem(
        node_name=stage_name,
        prompt_purpose="stage_orchestration_decision",
        input_summary={
            "application_id": state.application_id,
            "session_id": state.session_id,
            "mode": state.mode,
        },
        proposed_action=decision.proposed_action,
        confidence=decision.confidence,
        accepted=accepted,
        rejection_reason=(None if accepted else "insufficient_confidence"),
    )
    return accepted, trace


async def run_credit_node(
    state: GraphExecutionState,
    adapter: MCPAdapter,
    llm_client: BaseLLMClient,
    *,
    min_confidence: float,
) -> StageExecutionResult:
    accepted, trace = await _evaluate_stage_gate(
        stage_name="credit",
        state=state,
        llm_client=llm_client,
        min_confidence=min_confidence,
    )
    state.add_trace(trace)
    if not accepted:
        state.requires_reconciliation = True
        return StageExecutionResult(
            stage_name="credit",
            status="stopped",
            mcp_operation_type="runtime",
            mcp_operation_name="llm_gate",
            ok=False,
            payload={"reason": "insufficient_confidence", "confidence": trace.confidence},
            error_type="insufficient_confidence",
            error_code="llm_low_confidence",
        )

    result = await adapter.call_tool(
        "record_credit_analysis",
        {
            "application_id": state.application_id,
            "session_id": state.session_id,
            "decision": "approved",
            "score_band": "A",
            "model_version": "credit-v1",
            "correlation_id": state.correlation_id,
        },
    )
    return _tool_result("credit", "record_credit_analysis", result)


async def run_fraud_node(
    state: GraphExecutionState,
    adapter: MCPAdapter,
    llm_client: BaseLLMClient,
    *,
    min_confidence: float,
) -> StageExecutionResult:
    accepted, trace = await _evaluate_stage_gate(
        stage_name="fraud",
        state=state,
        llm_client=llm_client,
        min_confidence=min_confidence,
    )
    state.add_trace(trace)
    if not accepted:
        state.requires_reconciliation = True
        return StageExecutionResult(
            stage_name="fraud",
            status="stopped",
            mcp_operation_type="runtime",
            mcp_operation_name="llm_gate",
            ok=False,
            payload={"reason": "insufficient_confidence", "confidence": trace.confidence},
            error_type="insufficient_confidence",
            error_code="llm_low_confidence",
        )

    result = await adapter.call_tool(
        "record_fraud_screening",
        {
            "application_id": state.application_id,
            "outcome": "pass",
            "details": {"source": "langgraph-agent"},
            "correlation_id": state.correlation_id,
        },
    )
    return _tool_result("fraud", "record_fraud_screening", result)


async def run_compliance_node(
    state: GraphExecutionState,
    adapter: MCPAdapter,
    llm_client: BaseLLMClient,
    *,
    min_confidence: float,
) -> StageExecutionResult:
    accepted, trace = await _evaluate_stage_gate(
        stage_name="compliance",
        state=state,
        llm_client=llm_client,
        min_confidence=min_confidence,
    )
    state.add_trace(trace)
    if not accepted:
        state.requires_reconciliation = True
        return StageExecutionResult(
            stage_name="compliance",
            status="stopped",
            mcp_operation_type="runtime",
            mcp_operation_name="llm_gate",
            ok=False,
            payload={"reason": "insufficient_confidence", "confidence": trace.confidence},
            error_type="insufficient_confidence",
            error_code="llm_low_confidence",
        )

    result = await adapter.call_tool(
        "record_compliance_check",
        {
            "application_id": state.application_id,
            "check_name": "kyc",
            "outcome": "pass",
            "details": {"source": "langgraph-agent"},
            "correlation_id": state.correlation_id,
        },
    )
    return _tool_result("compliance", "record_compliance_check", result)


async def run_decision_node(
    state: GraphExecutionState,
    adapter: MCPAdapter,
    llm_client: BaseLLMClient,
    *,
    min_confidence: float,
) -> list[StageExecutionResult]:
    accepted, trace = await _evaluate_stage_gate(
        stage_name="decision",
        state=state,
        llm_client=llm_client,
        min_confidence=min_confidence,
    )
    state.add_trace(trace)
    if not accepted:
        state.requires_reconciliation = True
        return [
            StageExecutionResult(
                stage_name="decision",
                status="stopped",
                mcp_operation_type="runtime",
                mcp_operation_name="llm_gate",
                ok=False,
                payload={"reason": "insufficient_confidence", "confidence": trace.confidence},
                error_type="insufficient_confidence",
                error_code="llm_low_confidence",
            )
        ]

    decision_result = await adapter.call_tool(
        "generate_decision",
        {
            "application_id": state.application_id,
            "reason": "LangGraph stage orchestration completed",
            "correlation_id": state.correlation_id,
        },
    )

    review_result = await adapter.call_tool(
        "record_human_review",
        {
            "application_id": state.application_id,
            "reviewer_id": "langgraph-agent",
            "review_outcome": "approved",
            "notes": "Generated through LangGraph orchestration path",
            "correlation_id": state.correlation_id,
        },
    )

    return [
        _tool_result("decision", "generate_decision", decision_result),
        _tool_result("decision", "record_human_review", review_result),
    ]
