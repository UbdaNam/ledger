# Quickstart — LangGraph Agent Execution Layer

## Purpose

Validate that agent workflows run through real LangGraph orchestration over MCP, produce persisted history, and recover safely from interruptions without creating fake execution state.

## Prerequisites

- Python environment configured with project dependencies
- PostgreSQL reachable via `DATABASE_URL`
- schema applied from `src/schema.sql`
- MCP tools/resources and projection stack available in repository state

## 1) Baseline validation

- Run existing backend and MCP checks before graph validation.
- Confirm projection daemon can catch up on seeded workflows.

Expected outcome:

- Backend command/query paths are healthy before orchestration tests.

## 2) Run LangGraph workflow execution tests

- Execute unit tests for node transitions and stop/reconcile logic.
- Execute integration tests for persistence-backed workflow execution.

Expected outcome:

- Stage execution paths call MCP operations and produce persisted facts.

## 3) Run interruption and resume validation

- Trigger a partial/interrupted workflow.
- Invoke resume through runtime entrypoint.
- Verify Gas Town reconstruction gating behavior.

Expected outcome:

- `READY_TO_CONTINUE` sessions resume safely.
- `NEEDS_RECONCILIATION` sessions stop with explicit status.

## 4) Validate dashboard integration path

- Launch dashboard.
- Trigger workflow from control panel.
- Confirm dashboard path calls real graph runtime rather than a direct fallback sequence.

Expected outcome:

- Persisted outcomes and read views match runtime graph execution results.

## 5) Validate safety and honesty constraints

- Inject node/tool failure and low-confidence conditions.
- Confirm workflow does not fabricate successful completion.

Expected outcome:

- Explicit typed failures are surfaced.
- No fake progression is shown.

## Suggested verification commands

- `uv run pytest tests/unit/test_agents_graph.py tests/unit/test_agents_nodes.py -q`
- `uv run pytest tests/integration/test_agents_execution_integration.py tests/integration/test_agents_resume_integration.py tests/integration/test_dashboard_agents_integration.py -q`

## Implementation acceptance checklist

- [x] Graph runtime path returns `runtime_path=agents.runtime` for start/resume flows.
- [x] Stage execution mutates state through MCP tools only (no direct event-store write path in nodes).
- [x] LLM confidence gates trigger safe stop/reconciliation outcomes when insufficient.
- [x] Resume uses `reconstruct_agent_context()` and blocks unsafe partial sessions.
- [x] Dashboard workflow controls invoke runtime entrypoints, not hardcoded placeholder sequencing.
- [x] Integration checks confirm persisted events and resource views reflect runtime execution.

## Evidence log placeholders

- Unit command output:
  - `uv run pytest tests/unit/test_agents_state.py tests/unit/test_agents_graph.py tests/unit/test_agents_nodes.py tests/unit/test_agents_llm_boundaries.py tests/unit/test_agents_runtime_failures.py tests/unit/test_dashboard_agents_boundary.py tests/unit/test_dashboard_data_access.py -q`
  - Result: `12 passed`
- Integration command output:
  - `uv run pytest tests/integration/test_agents_execution_integration.py tests/integration/test_agents_resume_integration.py tests/integration/test_dashboard_agents_integration.py -q`
  - Result: `5 passed`
- Dashboard trigger verification notes:
  - Dashboard workflow calls now route through `execute_agent_workflow` and resume calls route through `resume_agent_workflow` in `src/dashboard/data_access.py`.
  - Integration test verifies runtime-path contract and persisted read-view parity.

## Scope discipline confirmation

This feature includes real orchestration, bounded LLM reasoning, safe recovery, and dashboard runtime integration only.

Explicitly deferred:

- bonus what-if packaging
- regulatory packaging workflows
- moving domain business rules into LangGraph nodes or Streamlit
