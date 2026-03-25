# Implementation Plan: CQRS Read Models & Projection Daemon

**Branch**: `006-cqrs-read-models-daemon` | **Date**: 2026-03-24 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/006-cqrs-read-models-daemon/spec.md`

## Summary

Feature 6 introduces the read side for the event-sourced system through projection
tables and a projection daemon that consumes persisted events in global order.
The plan adds `ApplicationSummary`, `AgentPerformance`, and `ComplianceAudit`
read models with checkpointed daemon progress, measurable lag, and rebuild support,
while preserving event-store truth and write-side decision ownership.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `asyncpg`, `pydantic`, `pytest`, `pytest-asyncio`  
**Storage**: PostgreSQL (`events`, `event_streams`, `projection_checkpoints`, read-model tables)  
**Testing**: `pytest` unit + real PostgreSQL-backed integration tests  
**Target Platform**: Local dev + CI with PostgreSQL connectivity  
**Project Type**: Single backend project (event store + projections + daemon)  
**Performance Goals**: Ordered incremental projection updates with bounded batch processing and restart-safe progress  
**Constraints**: No MCP/Streamlit/LangGraph feature work, no upcasting implementation, no integrity subsystem work, no fake output  
**Scale/Scope**: Read-side correctness and operational readiness only (projection logic, checkpoints, rebuild, lag awareness)

## Baseline Review Findings (Pre-Design)

- Schema already includes append-only `events` with `global_position` identity and index for global ordering.
- `projection_checkpoints` table exists and can be reused for daemon progress tracking.
- `EventStore.load_all(after_global_position, limit)` provides the required ordered event feed.
- Event metadata (`correlation_id`, `causation_id`) is normalized on append and available to projections.
- Write-side aggregate/handler flow is already isolated and must remain unaffected by read lag.

## Projection Table Design

### `application_summary_projection`

Purpose: read-side current state per application for query workflows.

Core columns:

- `application_id` (PK)
- `submitted` (bool)
- `credit_analysis_completed` (bool)
- `last_credit_decision` (text nullable)
- `compliance_status` (text nullable)
- `compliance_ready` (bool)
- `last_correlation_id` (text nullable)
- `last_causation_id` (text nullable)
- `last_event_global_position` (bigint)
- `updated_at` (timestamptz)

### `agent_performance_projection`

Purpose: aggregated agent/session performance and execution metrics.

Core columns:

- `session_id` (PK)
- `context_loaded` (bool)
- `credit_analysis_completed` (bool)
- `model_version` (text nullable)
- `completion_count` (bigint)
- `last_decision` (text nullable)
- `last_correlation_id` (text nullable)
- `last_causation_id` (text nullable)
- `last_event_global_position` (bigint)
- `updated_at` (timestamptz)

### `compliance_audit_projection`

Purpose: compliance/audit historical read views for governance review.

Core columns:

- `view_id` (PK or deterministic key)
- `application_id` (text nullable)
- `audit_ledger_id` (text nullable)
- `compliance_status` (text nullable)
- `readiness_reason` (text nullable)
- `audit_entry_count` (bigint)
- `latest_linked_stream_id` (text nullable)
- `latest_linked_event_reference` (text nullable)
- `last_correlation_id` (text nullable)
- `last_causation_id` (text nullable)
- `last_event_global_position` (bigint)
- `updated_at` (timestamptz)

### Checkpoint table usage

Existing `projection_checkpoints` rows keyed by `projection_name` are used for:

- `projection:application_summary`
- `projection:agent_performance`
- `projection:compliance_audit`
- optional daemon-coordinator checkpoint (if a single-runner mode is used)

## Daemon Processing Model

- Daemon reads ordered events using `load_all(after_global_position, limit)`.
- Events are processed in ascending `global_position` only.
- For each projection, event handlers apply idempotent upsert/update logic.
- Checkpoint updates occur only after successful processing of the batch (or position).
- Restart behavior: daemon resumes strictly from stored checkpoint + 1 semantics.
- Unknown/unhandled events are ignored safely (no checkpoint regression, no failure of unrelated projections).

## Checkpoint Strategy

- Persist last successfully applied `global_position` per projection.
- Never advance checkpoint past unapplied event.
- On startup, initialize missing checkpoint rows with `0`.
- Checkpoint progression is monotonic and validated in tests.
- Duplicate range prevention relies on monotonic checkpoint + idempotent upserts.

## Lag Handling Strategy

- Lag defined as `max(events.global_position) - checkpoint.last_seen_global_position`.
- Lag is read-side operational metadata; it does not impact write acceptance.
- Stale projections are acknowledged CQRS tradeoff and communicated as eventual-consistency behavior.
- Daemon exposes lag values/loggable metrics suitable for later MCP/dashboard consumption.

## Rebuild Strategy

- Rebuild truncates or resets read-model tables and corresponding checkpoints.
- Rebuild replays all persisted events from `global_position > 0` in order.
- Rebuild output must match incremental output for same event history.
- Rebuild remains read-side only and does not mutate event history.

## Testing Strategy

### Unit tests

- Projection event-application logic per projection module.
- Idempotent updates for repeated same-position application scenarios.
- Unknown event handling safety.
- Lag calculation helper behavior.

### Integration tests (real PostgreSQL-backed)

- Build/update projections from real persisted event history.
- Checkpoint progression across batches.
- Restart behavior from existing checkpoint.
- Rebuild correctness against same persisted history.
- Lag-aware scenarios where backlog exists.
- Verification that write-side flows remain correct with projection lag present.

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Projections derive from persisted event history only.
- [x] **No Fake Execution**: Evidence is produced from real daemon/projection runs and persisted events.
- [x] **Domain Logic Enforcement**: Write-side business decisions remain in aggregates/handlers.
- [x] **Structure & Submission Fidelity**: Scope constrained to read models, daemon, schema extensions, tests, docs.
- [x] **CQRS Discipline**: Read models are non-authoritative and lag-tolerant.
- [x] **Real Testing**: Unit + real PostgreSQL integration tests cover projection correctness and checkpoints.
- [x] **Honest Presentation**: Future MCP/dashboard compatibility documented only; no implementation now.
- [x] **History-Preserving Evolution**: No event history rewrite.
- [x] **Tradeoff Rule**: Correctness/replayability favored over convenience.

## Project Structure

### Documentation (this feature)

```text
specs/006-cqrs-read-models-daemon/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── projection-daemon-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── projections/
│   ├── daemon.py
│   ├── application_summary.py
│   ├── agent_performance.py
│   └── compliance_audit.py
├── event_store.py
├── models/
└── schema.sql

tests/
├── unit/
├── integration/
└── fixtures/
```

**Structure Decision**: Extend the existing single backend project with a focused
`src/projections/` module set, schema additions for read tables, and real integration tests.

## Post-Design Constitution Re-check

- [x] Event truth remains primary.
- [x] No fake execution/read-model fabrication introduced.
- [x] Projection discipline preserved (non-authoritative reads).
- [x] Scope discipline maintained (no MCP/dashboard/LangGraph/upcasting/integrity work).

## Complexity Tracking

No constitution violations requiring exception handling.

## Implementation Scope Verification (2026-03-25)

- Implemented: read-side projection tables, projection modules, checkpointed daemon,
  lag snapshots, rebuild flow, and unit/integration tests with real PostgreSQL persistence.
- Verified no deferred-scope functionality was introduced:
  - MCP
  - Streamlit/dashboard UI
  - LangGraph orchestration
  - upcasting framework
  - integrity subsystem

## Final Constitution Re-check (2026-03-25)

- [x] Event-sourced truth preserved (projections derive only from persisted events)
- [x] Real execution evidence captured (unit + PostgreSQL integration tests)
- [x] CQRS boundaries preserved (write-side correctness independent of projection lag)
- [x] Scope discipline maintained (no MCP/Streamlit/LangGraph/upcasting/integrity implementation)
