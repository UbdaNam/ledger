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

## 3) Run full MCP lifecycle test

- run `tests/test_mcp_lifecycle.py`
- drive complete lifecycle using MCP operations only

Expected outcomes:

- full lifecycle executes without direct internal function-call shortcuts
- command-side writes append real events
- query-side reads satisfy projection-first + exception policy
- trace metadata remains available through lifecycle responses

## 4) Scope and constitution confirmation

Before completion, verify:

- event store remains authoritative truth
- no fake MCP execution/results are introduced
- CQRS tool/resource split is preserved
- no Streamlit/LangGraph/bonus packaging work was added
