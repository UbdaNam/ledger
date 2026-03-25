# Quickstart — MCP Server & Tool/Resource Interface

## Purpose

Validate MCP command/query interface behavior against real event-store execution and projection/direct-stream read policies.

## Prerequisites

- Python environment configured
- PostgreSQL reachable via `DATABASE_URL`
- schema applied from `src/schema.sql`

## 1) Run MCP unit tests

- run MCP unit tests for tool request validation and typed structured errors
- validate tool precondition metadata shape and presence

Evidence:

- `uv run pytest tests/unit/test_mcp_server.py tests/unit/test_mcp_tools_schema.py tests/unit/test_mcp_tools_preconditions.py tests/unit/test_mcp_tools_errors.py tests/unit/test_mcp_resources_routing.py tests/unit/test_mcp_resources_schema.py tests/unit/test_mcp_tools_precondition_docs.py tests/unit/test_mcp_error_contract.py -q`
- Result: `13 passed`

Expected outcomes:

- invalid payloads are rejected with `validation_error`
- precondition violations are returned as typed `precondition_failed`
- error payload includes `error_type`, `error_code`, `message`, `details`, and `suggested_action`

## 2) Run MCP resource integration tests

- execute integration tests that query required resource URIs after real event persistence
- run projection daemon between writes and projection-backed reads when needed

Expected outcomes:

- projection-backed resources return projection state
- direct-stream exception resources return stream-derived history
- responses align with persisted truth

Evidence:

- `uv run pytest tests/integration/test_mcp_server_registration_integration.py tests/integration/test_mcp_resources_projection_integration.py tests/integration/test_mcp_resources_stream_exceptions_integration.py tests/integration/test_mcp_resources_lag_behavior_integration.py -q`
- Result: all tests passed in feature validation run.

## 3) Run full MCP lifecycle test

- run `tests/test_mcp_lifecycle.py`
- drive complete lifecycle using MCP operations only

Expected outcomes:

- full lifecycle executes without direct internal function-call shortcuts
- command-side writes append real events
- query-side reads satisfy projection-first + exception policy
- trace metadata remains available through lifecycle responses

Evidence:

- `uv run pytest tests/integration/test_mcp_tools_execution_integration.py tests/integration/test_mcp_tools_error_integration.py tests/integration/test_mcp_failure_reasoning_integration.py tests/integration/test_mcp_error_retryability_integration.py tests/test_mcp_lifecycle.py -q`
- Result: all tests passed in feature validation run.

Lifecycle assertions covered:

- MCP-only command path across all required tool steps
- persisted `loan:*`, `compliance:*`, `audit:*`, and `agent-session:*` stream verification
- projection catch-up behavior and post-catch-up resource correctness
- structured retryability semantics and machine-reasonable failure payloads
- correlation/causation trace coherence in persisted metadata

## 4) Scope and constitution confirmation

Before completion, verify:

- event store remains authoritative truth
- no fake MCP execution/results are introduced
- CQRS tool/resource split is preserved
- no Streamlit/LangGraph/bonus packaging work was added

Deferred scope confirmation:

- Streamlit dashboard work: deferred
- LangGraph UI orchestration: deferred
- bonus packaging/what-if workflows: deferred
