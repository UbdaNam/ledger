# Contract — Upcasting, Integrity, and Gas Town Recovery

## Overview

Internal contract for event-load upcasting, audit-chain integrity verification, and session crash recovery context reconstruction.

## Upcaster Registry Contract

### Registry behavior

- Registry keys: `(event_type, from_version)`
- Each registered transform maps one step to `to_version = from_version + 1`
- Registry can apply chained transformations until target/current version

### Upcasting guarantees

- Raw persisted event rows remain unchanged
- Upcasting is deterministic
- Inference is conservative:
  - use deterministic derivation only
  - use `null` when uncertain
  - emit explicit inference notes

### Initial concrete transition set

- `agent.session_context_loaded` v1 -> v2
- `agent.credit_analysis_completed` v1 -> v2
- `loan.credit_analysis_completed` v1 -> v2

For each transition above, newly required v2 fields must be derived only from persisted payload/metadata when deterministic; otherwise they must remain `null` with explicit note(s).

### Failure contract

- Missing required transition -> explicit upcasting error
- Non-deterministic transform behavior is prohibited

## EventStore Load Contract (with Upcasting)

- `load_stream(stream_id, ...)` returns events in stream order with upcasting applied in-memory.
- `load_all(after_global_position, ...)` returns events in global order with upcasting applied in-memory.
- Optional bypass hook may exist for tests that need raw storage comparison.

## Integrity Chain Contract

### Chain input

Per persisted event (global order):

- `event_id`
- `stream_id`
- `stream_position`
- `global_position`
- `event_type`
- `event_version`
- canonical `payload`
- canonical `metadata`
- `recorded_at`

### Hash construction

- `event_fingerprint = SHA256(canonical_event_material)`
- `link_hash = SHA256(previous_link_hash + event_fingerprint)`
- Genesis `previous_link_hash` is a stable constant

### Verification output

- `is_valid`
- `evaluated_count`
- `first_failing_global_position` (nullable)
- `expected_hash` / `actual_hash` at first failure

## Gas Town Recovery Contract

### `reconstruct_agent_context(session_id)`

Returns recovery artifact containing:

- session identity
- completion safety status (`READY_TO_CONTINUE` | `NEEDS_RECONCILIATION`)
- last completed action
- pending work reason (if any)
- summarized older history
- critical recent events preserved verbatim

### Safety classification rules

- If replay indicates unresolved intermediate state, return `NEEDS_RECONCILIATION`
- No synthetic completion or fabricated decisions are allowed
- Source of reconstruction is persisted event history only

## Deferred Scope (Explicit)

Not part of this feature:

- MCP interfaces
- Streamlit/dashboard implementation
- LangGraph UI orchestration wiring
- Bonus what-if / regulatory package work
