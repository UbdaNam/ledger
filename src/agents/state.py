from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

StageName = Literal["bootstrap", "credit", "fraud", "compliance", "decision", "complete"]
StageStatus = Literal["succeeded", "failed", "stopped", "skipped"]


@dataclass(frozen=True)
class StageExecutionResult:
    stage_name: StageName
    status: StageStatus
    mcp_operation_type: str
    mcp_operation_name: str
    ok: bool
    payload: dict[str, Any]
    error_type: str | None = None
    error_code: str | None = None
    recorded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ReasoningTraceItem:
    node_name: str
    prompt_purpose: str
    input_summary: dict[str, Any]
    proposed_action: str
    confidence: float | None
    accepted: bool
    rejection_reason: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class GraphExecutionState:
    execution_id: str
    application_id: str
    session_id: str
    mode: str
    initiated_by: str
    correlation_id: str
    current_stage: StageName | None = None
    next_stage: StageName | None = "bootstrap"
    stage_results: list[StageExecutionResult] = field(default_factory=list)
    resource_snapshots: dict[str, dict[str, Any]] = field(default_factory=dict)
    llm_reasoning_trace: list[ReasoningTraceItem] = field(default_factory=list)
    confidence: float | None = None
    halt_reason: str | None = None
    requires_reconciliation: bool = False
    resume_checkpoint: int | None = None
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def add_stage_result(self, result: StageExecutionResult) -> None:
        self.stage_results.append(result)
        self.current_stage = result.stage_name
        if result.status in {"failed", "stopped"}:
            self.halt_reason = result.error_type or result.error_code or "execution_halted"

    def add_trace(self, trace_item: ReasoningTraceItem) -> None:
        self.llm_reasoning_trace.append(trace_item)

    def is_terminal(self) -> bool:
        if self.requires_reconciliation:
            return True
        if self.halt_reason is not None:
            return True
        if self.current_stage == "complete":
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "application_id": self.application_id,
            "session_id": self.session_id,
            "mode": self.mode,
            "initiated_by": self.initiated_by,
            "correlation_id": self.correlation_id,
            "current_stage": self.current_stage,
            "next_stage": self.next_stage,
            "stage_results": [result.to_dict() for result in self.stage_results],
            "resource_snapshots": self.resource_snapshots,
            "llm_reasoning_trace": [trace.to_dict() for trace in self.llm_reasoning_trace],
            "confidence": self.confidence,
            "halt_reason": self.halt_reason,
            "requires_reconciliation": self.requires_reconciliation,
            "resume_checkpoint": self.resume_checkpoint,
            "started_at": self.started_at,
        }


def create_execution_state(
    *,
    application_id: str,
    session_id: str,
    mode: str,
    initiated_by: str,
    correlation_id: str | None = None,
) -> GraphExecutionState:
    normalized_application_id = application_id.strip()
    normalized_session_id = session_id.strip()
    if not normalized_application_id:
        raise ValueError("application_id must not be empty")
    if not normalized_session_id:
        raise ValueError("session_id must not be empty")

    execution_id = f"exec-{uuid4()}"
    resolved_correlation_id = (correlation_id or f"agent-exec-{uuid4()}").strip()
    if not resolved_correlation_id:
        raise ValueError("correlation_id must not be empty")

    return GraphExecutionState(
        execution_id=execution_id,
        application_id=normalized_application_id,
        session_id=normalized_session_id,
        mode=mode,
        initiated_by=initiated_by,
        correlation_id=resolved_correlation_id,
    )


def assert_non_authoritative_runtime_state(state: GraphExecutionState) -> None:
    if state.resource_snapshots.get("event_store_append"):
        raise RuntimeError("graph runtime state must not include append authority")
    for result in state.stage_results:
        if result.mcp_operation_type not in {"tool", "resource", "runtime"}:
            raise RuntimeError("invalid operation type in runtime state")
