# Contract — LangGraph Agent Execution Layer Interface

## Overview

This contract defines boundaries between the LangGraph orchestration layer, MCP system interface, Gas Town recovery, and Streamlit dashboard trigger path.

The orchestration layer coordinates workflow stages but does not become a source of truth.

## Runtime Entrypoints

### Start Execution

- `execute_agent_workflow(application_id, session_id, context)`
- Required behavior:
  - start session via MCP `start_agent_session` if not already established
  - execute graph stages in safe order
  - return structured stage results and terminal status

### Resume Execution

- `resume_agent_workflow(application_id, session_id, context)`
- Required behavior:
  - perform `reconstruct_agent_context(event_store, session_id)` gate
  - allow continuation only when status is `READY_TO_CONTINUE`
  - emit explicit reconciliation-required response on unsafe reconstruction

## MCP Interaction Rules

### Allowed write operations (tools)

- `start_agent_session`
- `record_credit_analysis`
- `record_fraud_screening`
- `record_compliance_check`
- `generate_decision`
- `record_human_review` (for explicit reconciliation/low-confidence paths)

### Allowed read operations (resources)

- `ledger://applications/{id}`
- `ledger://applications/{id}/compliance`
- `ledger://applications/{id}/audit-trail`
- `ledger://agents/{id}/performance`
- `ledger://agents/{id}/sessions/{session_id}`
- `ledger://ledger/health`

### Disallowed shortcuts

- Direct event-store writes from graph nodes
- Command-handler invocation bypassing MCP contracts
- Dashboard-side orchestration logic that reproduces graph stage behavior

## LLM Usage Contract

- LLM output is advisory for orchestration reasoning only.
- LLM must not be treated as domain-rule authority.
- Any proposed action must execute through MCP and be validated by domain handlers.
- Low-confidence or ambiguous reasoning must route to explicit stop/reconciliation, not fabricated continuation.

## Failure and Safety Contract

- All failures are returned as typed, explicit responses.
- Non-retryable domain failures stop the current stage and surface actionable status.
- Infrastructure/read failures trigger safe stop with retry/reconciliation guidance.
- Unsafe resume reconstruction (`NEEDS_RECONCILIATION`) blocks continuation and returns explicit status.

## Dashboard Integration Contract

- Dashboard workflow initiation calls runtime entrypoints only.
- Dashboard displays returned stage results and persisted read views.
- Dashboard must not claim success until backend execution reports success and persisted reads reflect expected outcomes.

## Testability Contract

- Unit tests validate stage transitions, LLM-boundary behavior, and stop/reconcile gating with fakes.
- Integration tests validate persistence-backed execution, typed failure propagation, safe resume, and dashboard-to-runtime routing.

## Scope Exclusions

- No bonus what-if packaging.
- No regulatory packaging automation.
- No migration of aggregate business rules into graph prompts/nodes.
