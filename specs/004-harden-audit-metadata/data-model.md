# Data Model: Foundation Hardening & Audit Metadata

## Overview

This feature hardens existing write-side models and aggregate state semantics. No
new final-scope aggregates are introduced.

## Entities

### 1) EventTraceMetadata

- **Purpose**: Enforce per-event traceability across command flows.
- **Fields**:
  - `correlation_id` (string, non-empty)
  - `causation_id` (string, non-empty)
- **Validation rules**:
  - both fields required for newly appended hardened command events
  - values must be normalized non-empty strings
  - dual-stream events created in one operation share the same `correlation_id`

### 2) AgentSessionModelContext

- **Purpose**: Capture model-version assumptions for session completion validity.
- **Fields**:
  - `session_id` (string)
  - `context_loaded` (bool)
  - `context_model_version` (string | null)
  - `credit_analysis_completed` (bool)
- **Validation rules**:
  - completion requires context loaded
  - completion guard validates model-version assumptions
  - ambiguous/mismatched assumptions must be rejected

### 3) LoanApplicationLifecycleState

- **Purpose**: Provide clearer replay-derived lifecycle tracking.
- **Fields**:
  - `application_id` (string)
  - `submitted` (bool)
  - `credit_analysis_completed` (bool)
  - `last_credit_result` (string | null)
  - `lifecycle_phase` (derived string; additive readability)
- **Validation rules**:
  - cannot complete credit analysis before submission
  - cannot submit twice
  - cannot complete credit analysis twice

### 4) ConcurrencyLoserReevaluationFlow

- **Purpose**: Operational correctness rule for optimistic-concurrency losers.
- **Steps**:
  - `reload_latest_history`
  - `replay_aggregate_state`
  - `re_evaluate_decision`
  - `append_if_still_valid` or `reject_if_invalid`
- **Validation rules**:
  - no blind retry append with stale assumptions
  - reevaluation must use latest persisted history

## Relationships

- `EventTraceMetadata` is attached to all newly persisted `StoredEvent.metadata`
  entries created by hardened handlers.
- `AgentSessionModelContext` and `LoanApplicationLifecycleState` are replay-derived
  aggregate states used for domain guard decisions.
- `ConcurrencyLoserReevaluationFlow` depends on fresh `EventStore.load_stream` +
  aggregate replay before follow-up decisions under contention.

## Backward-Compatibility Notes

- Existing historical events without trace metadata or model-version context remain
  readable and replayable.
- Hardening applies to newly appended events/flows without rewriting event history.
