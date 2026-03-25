# Quickstart — CQRS Read Models & Projection Daemon

## Purpose

Validate read-side projections and daemon behavior using real EventStore persistence.

## Prerequisites

- Python environment configured for repository
- PostgreSQL reachable via `DATABASE_URL`
- EventStore schema applied (`src/schema.sql`)

## 1) Run unit tests for projection logic

- execute projection applier unit tests
- verify event-to-row mapping and idempotent updates
- verify unknown event handling safety

Expected outcomes:

- deterministic projection row updates
- no crashes on unrelated event types

## 2) Run integration tests with real PostgreSQL

- persist write-side events through handlers/EventStore
- run projection daemon incrementally
- verify projection rows in all three projection tables

Expected outcomes:

- rows reflect persisted event history
- checkpoint rows progress correctly

## 3) Verify checkpoint restart behavior

- run daemon for initial batch
- stop/restart daemon
- run next batch from stored checkpoint

Expected outcomes:

- no skipped event ranges
- no duplicate outcomes from restart

## 4) Verify rebuild behavior

- clear projection tables/checkpoints
- replay full history via rebuild mode
- compare outputs to incremental run outputs

Expected outcomes:

- equivalent projection terminal state
- reproducibility from history confirmed

## 5) Verify lag handling assumptions

- create event backlog larger than one batch
- inspect lag before and after daemon passes

Expected outcomes:

- lag is measurable as pending global positions
- lag is treated as read-side concern only

## 6) Scope safety confirmation

Before completion, verify no deferred work was added:

- MCP resources/endpoints
- Streamlit/dashboard work
- LangGraph orchestration changes
- upcasting framework
- integrity subsystem

## Implementation verification evidence (2026-03-25)

Executed verification commands:

- `uv run pytest tests/unit/test_application_summary_projection.py tests/unit/test_agent_performance_projection.py tests/unit/test_compliance_audit_projection.py tests/unit/test_projection_daemon.py tests/unit/test_projection_lag_calculation.py -q`
  - result: `11 passed`
- `uv run pytest tests/integration/test_application_summary_projection_integration.py tests/integration/test_agent_performance_projection_integration.py -q`
  - result: `2 passed`
- `uv run pytest tests/integration/test_projection_schema_assumptions.py tests/integration/test_projection_checkpoint_schema_assumptions.py tests/integration/test_compliance_audit_projection_integration.py tests/integration/test_projection_daemon_checkpoint_progression.py tests/integration/test_projection_daemon_restart_resume.py tests/integration/test_projection_daemon_rebuild_equivalence.py tests/integration/test_projection_daemon_full_flow.py tests/integration/test_projection_rebuild_from_history.py tests/integration/test_projection_rebuild_consistency.py tests/integration/test_write_side_independent_of_projection_lag.py -q`
  - result: `10 passed`

Coverage confirmed by real persistence-backed assertions:

- Projection table writes from persisted events
- Checkpoint monotonic progression
- Restart/resume correctness from stored checkpoints
- Rebuild equivalence and history-based regeneration
- Read-lag visibility while write-side correctness remains unaffected

Scope discipline confirmation:

- No MCP resources/endpoints added
- No Streamlit/dashboard work added
- No LangGraph orchestration added
- No upcasting implementation added
- No integrity subsystem changes added
