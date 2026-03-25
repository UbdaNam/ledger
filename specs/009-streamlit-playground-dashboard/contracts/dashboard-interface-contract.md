# Contract — Streamlit Playground Dashboard Interface

## Overview

This contract defines the presentation-to-backend boundary for the Streamlit dashboard.
The dashboard is non-authoritative and must invoke real backend behavior for all meaningful actions.

## Invocation Boundary

### Write/control actions (must use command-side execution)

Dashboard control actions map to backend tool calls:

- `initialize_sample_application` -> `submit_application` (+ optional `start_agent_session`)
- `run_agentic_workflow` -> ordered MCP tool sequence (`start_agent_session` -> `submit_application` -> `record_credit_analysis` -> `record_fraud_screening` -> `record_compliance_check` -> `generate_decision` -> `record_human_review`)
- `restart_or_resume` -> existing backend-supported restart/recovery path only
- `run_integrity_check` -> `run_integrity_check`

### Read actions (must use query-side resources or justified event reads)

- `application_status` -> `ledger://applications/{id}`
- `compliance_view` -> `ledger://applications/{id}/compliance`
- `audit_trail_view` -> `ledger://applications/{id}/audit-trail`
- `agent_performance_view` -> `ledger://agents/{id}/performance`
- `agent_session_view` -> `ledger://agents/{id}/sessions/{session_id}`
- `ledger_health_view` -> `ledger://ledger/health`
- `event_feed` -> persisted event-store global stream read path (`load_all_raw`) in global order

## Response Handling Contract

### Successful action/result handling

- Dashboard displays backend response payload verbatim or field-projected for readability.
- Dashboard may add presentation metadata only (panel timestamp, formatting), never inferred business outcomes.

### Error handling

- If backend provides typed errors (`error_type`, `error_code`, `message`, `details`, `suggested_action`, `retryable`), dashboard must preserve and present these fields.
- Dashboard must not convert failed backend actions into success-like UI state.

## Refresh & Recency Contract

- Dashboard supports explicit manual refresh and interval-based auto-refresh.
- Every panel includes recency markers using backend-provided positions/timestamps where available.
- Projection-backed panels should display lag awareness when health resource reports non-zero lag.

## Sample Input Contract

- Sample input generation is allowed for demo seeding only.
- All sample inputs must be explicitly labeled as sample/demo input.
- Sample input must still execute through real backend command paths.
- Dashboard must never render fabricated downstream progress after sample initialization.

## Presentation-Only Guarantees

- Dashboard must not implement aggregate invariants, compliance rules, or audit linkage logic.
- Dashboard must not directly mutate event-store tables.
- Dashboard session state is strictly UI convenience and never authoritative.

## Scope Exclusions

- No bonus what-if workflow packaging.
- No regulatory packaging automation.
- No migration of business logic to Streamlit layer.
