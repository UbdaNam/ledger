# Quickstart — Streamlit Playground Dashboard

## Purpose

Validate that the Streamlit dashboard provides a presentable control and observability surface while remaining a real, non-authoritative presentation layer over persisted backend state.

## Prerequisites

- Python environment configured
- PostgreSQL reachable via `DATABASE_URL`
- schema applied from `src/schema.sql`
- existing MCP/backend features available in repository state

## 1) Run focused backend and MCP baseline checks

- Run focused MCP and lifecycle checks before dashboard walkthrough.

Expected outcome:

- Backend control and read paths are healthy before UI exercise.

## 2) Launch dashboard

- Start Streamlit app from `src/dashboard/streamlit_app.py`.
- Presenter note: use the **Initialize Sample Application** control to seed demo IDs; this is sample input only and all outcomes still come from real backend execution.
- Confirm dashboard opens with panels:
  - controls
  - live event feed
  - application/aggregate status
  - compliance/audit
  - agent/session
  - health/integrity/recovery

Expected outcome:

- UI loads without fabricating state and displays empty-state hints when no records exist.

## 3) Validate control actions route to real backend execution

- Use controls to initialize a sample application (labeled sample input).
- Trigger workflow run via real backend path.
- Trigger restart/resume only if current state supports it.

Expected outcome:

- Control results display real backend response payloads/errors.
- Persisted state changes are visible in subsequent panel refreshes.

## 4) Validate near-real-time feed and panel recency

- Enable auto-refresh and/or use manual refresh.
- Confirm event feed updates from persisted global event history.
- Confirm panels show recency markers and lag-aware messaging where applicable.

Expected outcome:

- Feed shows ordered persisted events.
- Application/compliance/audit/agent/session panels match backend state.

## 5) Validate health, integrity, and recovery paths

- Trigger integrity check from dashboard action.
- Inspect health panel for projection lag and max global position.
- Inspect agent/session panel for persisted recovery status and pending-work indicators where present.

Expected outcome:

- Integrity and recovery values come from real backend outputs.

## 6) Manual end-to-end demo validation checklist

- [ ] Presenter initializes sample app in under 3 minutes.
- [ ] Workflow action path updates persisted state and appears in event feed.
- [ ] Compliance/audit views reflect real records.
- [ ] Agent/session panel reflects persisted execution/recovery state.
- [ ] Health/integrity panel shows real lag/integrity data.
- [ ] No fabricated progress/state appears.

## Scope discipline confirmation

This feature includes presentation, observability, and safe backend interaction only.

Explicitly deferred:

- bonus what-if packaging
- regulatory packaging workflows
- any migration of domain/business rule enforcement into Streamlit

## Implementation evidence (current)

- Focused dashboard validation command:
  - `uv run pytest tests/unit/test_dashboard_state.py tests/unit/test_dashboard_components.py tests/unit/test_dashboard_data_access.py tests/integration/test_dashboard_backend_invocation.py -q`
- Current result snapshot: `11 passed`.
