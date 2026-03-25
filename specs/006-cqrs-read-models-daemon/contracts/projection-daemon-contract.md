# Contract — Projection Daemon and Read Models

## Overview

Defines read-side contract for projection processing from persisted events. This contract is internal implementation-facing and bounded to projection behavior.

## Daemon Contract

### Input source

- Ordered events from EventStore via global position.
- Query shape: events where `global_position > checkpoint` ordered ascending, limited by batch size.

### Processing guarantees

- Processes events in strict ascending `global_position` order.
- Applies projection updates before committing checkpoint advancement.
- Never advances checkpoint beyond successfully applied event range.

### Restart contract

- On startup, daemon reads checkpoint for each projection.
- Missing checkpoint initializes to `0`.
- Resume starts from `checkpoint + 1` semantics.

## Projection Applier Contract

Each projection module implements an applier interface conceptually equivalent to:

- `apply_event(event) -> None`
- `rebuild_from_history() -> None` (or daemon-driven rebuild mode)
- optional `compute_lag() -> LagSnapshot`

Behavior rules:

- Unknown events are ignored safely.
- Upsert semantics are idempotent for repeated processing.
- Read-side state must be reproducible from history.

## Table Contracts

### application_summary_projection

- one row per `application_id`
- current-state fields only, plus trace/position metadata

### agent_performance_projection

- one row per `session_id`
- aggregated performance counts and last-known attributes

### compliance_audit_projection

- governance-oriented read fields for compliance and audit linkage review

### projection_checkpoints

- one row per projection
- monotonic `last_seen_global_position`

## Lag Contract

Lag definition:

- `lag = max(events.global_position) - checkpoint.last_seen_global_position`

Interpretation:

- Lag > 0 indicates eventual-consistency delay on read side.
- Lag does not block write-side correctness or event appends.

## Rebuild Contract

Rebuild mode must:

1. Reset/clear projection tables and projection checkpoints.
2. Replay persisted events from earliest position in order.
3. Produce equivalent terminal state compared to incremental processing.

## Deferred Scope (Explicit)

Not implemented in this feature:

- MCP resources/endpoints
- Streamlit/dashboard presentation layers
- LangGraph orchestration changes
- Event upcasting framework
- Integrity subsystem
