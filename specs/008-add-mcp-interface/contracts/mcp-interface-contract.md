# Contract — MCP Server & Tool/Resource Interface

## Overview

Internal contract for exposing command and query capabilities via MCP while preserving event-sourced CQRS architecture.

## Tool Contract

### Required tool names

- `submit_application`
- `record_credit_analysis`
- `record_fraud_screening`
- `record_compliance_check`
- `generate_decision`
- `record_human_review`
- `start_agent_session`
- `run_integrity_check`

### Tool execution guarantees

- Tools MUST invoke real command/domain logic and append via real event-store paths.
- Tools MUST preserve/propagate trace metadata (`correlation_id`, `causation_id`) through command execution.
- MCP layer MUST NOT duplicate aggregate/handler business rule enforcement.

### Tool response envelope

- Success:
  - `ok=true`
  - `tool_name`
  - `result_type`
  - `stream_ids`
  - `appended_event_count`
  - `stream_versions`
  - `trace_context` (when present)
- Error:
  - `ok=false`
  - `tool_name`
  - `error_type`
  - `error_code`
  - `message`
  - `details`
  - `suggested_action` (nullable)
  - `retryable`

### Error type set

- `validation_error`
- `precondition_failed`
- `domain_rejection`
- `not_found`
- `conflict`
- `infrastructure_error`

### Tool precondition metadata contract

Each tool definition includes structured precondition metadata containing:

- required prior lifecycle state(s)
- required identifiers/fields
- known invalid-order examples
- recommended next action(s) for recovery

## Resource Contract

### Required resource URIs

- `ledger://applications/{id}`
- `ledger://applications/{id}/compliance`
- `ledger://applications/{id}/audit-trail`
- `ledger://agents/{id}/performance`
- `ledger://agents/{id}/sessions/{session_id}`
- `ledger://ledger/health`

### Loading strategy

- Projection-first resources:
  - `ledger://applications/{id}`
  - `ledger://applications/{id}/compliance`
  - `ledger://agents/{id}/performance`
  - `ledger://ledger/health`
- Direct-stream exception resources (justified):
  - `ledger://applications/{id}/audit-trail`
  - `ledger://agents/{id}/sessions/{session_id}`

### Resource response shape

- `uri`
- `resource_type`
- `loaded_from` (`projection` | `stream_exception`)
- `data`
- `as_of_global_position` (nullable)

## Lifecycle Contract (MCP-only)

The full lifecycle must be drivable via MCP operations only, without direct internal function-call shortcuts:

1. `start_agent_session`
2. `submit_application`
3. `record_credit_analysis`
4. `record_fraud_screening`
5. `record_compliance_check`
6. `generate_decision`
7. `record_human_review`
8. `run_integrity_check`
9. Resource verification calls

## Scope Boundaries

This feature excludes:

- Streamlit/dashboard implementation
- LangGraph UI wiring
- bonus what-if/regulatory packaging workflows
