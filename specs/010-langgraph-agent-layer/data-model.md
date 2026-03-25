# Data Model — LangGraph Agent Execution Layer

## Entity: AgentExecutionRequest

### Identity

- `execution_id: str`

### Fields

- `application_id: str`
- `session_id: str`
- `mode: str` (`start` | `resume`)
- `initiated_by: str` (`dashboard` | `api` | `internal`)
- `correlation_id: str`
- `requested_at: str`

### Validation Rules

- `application_id` and `session_id` are mandatory for all execution modes.
- `mode=resume` requires reconstruction gate pass before stage continuation.
- Request is orchestration intent only; not authoritative business state.

---

## Entity: GraphExecutionState

### Identity

- `execution_id: str`

### Fields

- `application_id: str`
- `session_id: str`
- `current_stage: str | None`
- `next_stage: str | None`
- `stage_results: list[StageExecutionResult]`
- `resource_snapshots: dict[str, dict]`
- `llm_reasoning_trace: list[ReasoningTraceItem]`
- `confidence: float | None`
- `halt_reason: str | None`
- `requires_reconciliation: bool`
- `resume_checkpoint: int | None`

### Validation Rules

- State is runtime-only and non-authoritative.
- `requires_reconciliation=True` forbids downstream write-stage execution.
- `confidence` gates optional stop/review paths but never overrides domain validation.

---

## Entity: StageExecutionResult

### Identity

- `stage_result_id: str`

### Fields

- `stage_name: str` (`credit` | `fraud` | `compliance` | `orchestrator`)
- `status: str` (`succeeded` | `failed` | `stopped` | `skipped`)
- `mcp_operation_type: str` (`tool` | `resource`)
- `mcp_operation_name: str`
- `ok: bool`
- `payload: dict`
- `error_type: str | None`
- `error_code: str | None`
- `recorded_at: str`

### Validation Rules

- Each stage result must preserve MCP response envelope fields.
- Failed result cannot be rewritten into success.
- Write-stage success is valid only when backing MCP tool reports success.

---

## Entity: ReasoningTraceItem

### Identity

- `trace_id: str`

### Fields

- `node_name: str`
- `prompt_purpose: str`
- `input_summary: dict`
- `proposed_action: str`
- `confidence: float | None`
- `accepted: bool`
- `rejection_reason: str | None`
- `timestamp: str`

### Validation Rules

- Trace item supports explainability and debugging only.
- Proposed actions must still be executed through MCP and validated by domain logic.

---

## Entity: RecoveryAssessment

### Identity

- `session_id: str`

### Fields

- `status: str` (`READY_TO_CONTINUE` | `NEEDS_RECONCILIATION`)
- `session_health_status: str`
- `last_completed_action: str | None`
- `pending_work_items: list[str]`
- `pending_work_reason: str | None`
- `history_summary: dict`
- `critical_recent_events: list[dict]`
- `event_count: int`

### Validation Rules

- Produced only from persisted event history reconstruction.
- `NEEDS_RECONCILIATION` must block auto-continuation.

---

## Entity: DashboardWorkflowInvocation

### Identity

- `invocation_id: str`

### Fields

- `application_id: str`
- `session_id: str`
- `action_type: str` (`run_graph` | `resume_graph`)
- `execution_id: str`
- `result_summary: dict`
- `invoked_at: str`

### Validation Rules

- Dashboard invocation delegates orchestration to agent runtime/graph.
- Dashboard stores no authoritative workflow status.

---

## Cross-Entity Rules

- Authoritative business truth remains persisted events and projection-backed reads.
- Graph execution state and reasoning trace are orchestration artifacts, not source-of-truth records.
- Resume is permitted only after RecoveryAssessment indicates safe continuation.
- Low-confidence, infra failure, or unsafe reconstruction must produce explicit stop/reconciliation outcomes.
- Dashboard view updates must come from persisted reads after graph execution steps.
