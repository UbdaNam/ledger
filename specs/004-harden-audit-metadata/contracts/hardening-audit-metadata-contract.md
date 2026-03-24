# Contract: Foundation Hardening & Audit Metadata

## Scope

Internal write-side hardening contract for event metadata traceability, session
model-version guards, lifecycle readability, and concurrency loser re-evaluation.

## 1) Event Metadata Propagation Contract

### Input Contract

- Command flows that append events must provide trace context values used to set:
  - `correlation_id`
  - `causation_id`

### Persistence Contract

- Each newly persisted event from hardened handlers must include both fields in
  event metadata.
- For atomic dual-stream operations in one command flow:
  - both events share the same `correlation_id`
  - `causation_id` is valid and traceable for each event

### Prohibitions

- No bypass of EventStore append path for metadata persistence.
- No synthetic post-hoc metadata rewriting of historical events.

## 2) AgentSession Model-Version Guard Contract

### Context Establishment Contract

- Session context loading must establish explicit model-version context for
  hardened flows.

### Completion Guard Contract

- Session completion must fail when model-version assumptions are missing,
  ambiguous, or incompatible for the current hardened decision path.

## 3) Aggregate Lifecycle Clarity Contract

- `LoanApplication` and `AgentSession` must expose clearer lifecycle/readability
  semantics while preserving existing event-driven transition rules.
- No new final-scope aggregate introduction is allowed.

## 4) Concurrency Loser Re-evaluation Contract

### Required Sequence

1. Catch optimistic concurrency loser outcome.
2. Reload latest event history.
3. Replay aggregate state from persisted events.
4. Re-evaluate domain decision validity.
5. Append only if still valid; otherwise reject.

### Prohibitions

- Blind retry with stale assumptions.
- Unbounded retry loops.

## 5) Test Evidence Contract

Required proof includes:

- metadata persistence/correctness tests (unit + integration)
- model-version guard enforcement tests (unit + integration)
- loser-side reload/replay/re-evaluate behavior tests
- real PostgreSQL-backed execution for persistence claims

## 6) Scope Discipline Contract

This feature must not implement deferred capabilities:

- ComplianceRecord
- AuditLedger
- projection/read-side expansion
- MCP server changes
- Streamlit dashboard additions
- LangGraph orchestration changes (except strictly required compatibility)
- upcasting pipeline implementation
- integrity subsystem implementation
