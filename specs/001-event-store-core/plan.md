# Implementation Plan: Event Store Core

**Branch**: `001-event-store-core` | **Date**: 2026-03-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-event-store-core/spec.md`

## Summary

Build an interim, production-real event store foundation using Python + uv + PostgreSQL.
The implementation delivers immutable append-only event persistence, optimistic concurrency,
ordered replay, stream metadata, and archival controls. The feature strictly limits scope
to `src/schema.sql`, `src/event_store.py`, and `src/models/events.py` plus minimal test helpers.

## Technical Context

**Language/Version**: Python 3.12  
**Primary Dependencies**: `asyncpg` (async PostgreSQL driver), `pydantic` (event model validation), uv (project/dependency/runtime tooling)  
**Storage**: PostgreSQL 16 (primary system-of-record database)  
**Testing**: `pytest`, `pytest-asyncio` against real PostgreSQL instance  
**Target Platform**: Linux-compatible container and local Windows/macOS developer environments  
**Project Type**: backend domain infrastructure module (no REST API)  
**Performance Goals**: deterministic append/load semantics; sustain sequential append throughput suitable for local and CI validation (initial target: 200+ events/sec single writer in dev profile)  
**Constraints**: append-only immutability, transactional append+outbox, strict `expected_version` checks, no aggregates/handlers/MCP/Streamlit/LangGraph, exact required file structure  
**Scale/Scope**: Feature 1 only: foundational event store for future aggregate/command/projection features

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

### Pre-Phase 0 Gate

- [x] **Event-Sourced Truth First**: Event rows in PostgreSQL are the only source-of-truth for business history; no mutable state table is treated as authority.
- [x] **No Fake Execution**: All acceptance outputs derive from real DB transactions and persisted events.
- [x] **Domain Logic Enforcement**: This feature intentionally excludes domain command rules and only provides store-level invariants.
- [x] **Structure & Submission Fidelity**: Required files (`src/schema.sql`, `src/event_store.py`, `src/models/events.py`) are preserved.
- [x] **CQRS Discipline**: Write-side append and replay reads are in scope; projections are deferred.
- [x] **Real Testing**: Plan uses real PostgreSQL integration tests, not mocked correctness guarantees.
- [x] **Honest Presentation**: No dashboard/orchestration layer is included.
- [x] **History-Preserving Evolution**: Immutable history semantics are specified; no rewrite path.
- [x] **Tradeoff Rule**: Simplicity choices preserve correctness and replayability first.

### Post-Phase 1 Re-check

- [x] Schema/data model/contracts maintain event store as sole truth.
- [x] Transaction flow guarantees append+outbox atomicity with optimistic concurrency.
- [x] Deferred-work list cleanly excludes out-of-scope systems from this feature.

## Project Structure

### Documentation (this feature)

```text
specs/001-event-store-core/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── event-store-interface.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── schema.sql
├── event_store.py
└── models/
    └── events.py

tests/
├── integration/
└── fixtures/
```

**Structure Decision**: Single-project Python module structure. Only required files are mandated for Feature 1; test/support files may be added minimally for real PostgreSQL validation.

## Phase 0: Outline & Research Plan

Research tasks resolved in [research.md](./research.md):

1. Best practice for append-only immutable event table in PostgreSQL.
2. Stream ordering and global ordering strategy (per-stream `stream_position` + global monotonic identity).
3. Async Python PostgreSQL access approach (`asyncpg`) compatible with uv-managed project.
4. Deterministic serialization guidance for payload/metadata JSON.
5. Transaction sequence for append with `expected_version` and outbox atomicity.

## Phase 1: Design & Contracts Plan

Artifacts created:

- [data-model.md](./data-model.md)
- [contracts/event-store-interface.md](./contracts/event-store-interface.md)
- [quickstart.md](./quickstart.md)

Key design commitments:

- **events** table is immutable append-only (no update/delete in normal code paths).
- **event_streams** maintains stream version, archival status, timestamps, and metadata summary.
- **projection_checkpoints** and **outbox** are foundational required tables, present now even if minimally used.
- `append` transaction sequence:
  1. Lock/initialize stream row.
  2. Validate `expected_version`.
  3. Assign next stream positions.
  4. Insert event rows.
  5. Update stream metadata/version.
  6. Insert outbox rows.
  7. Commit atomically.

## Deferred Work (Explicitly Out of Scope)

- Aggregate reconstruction and domain command handlers.
- Projection workers and checkpoint advancement workflows.
- MCP interfaces, Streamlit dashboard, LangGraph orchestration.
- Event upcasting/version migration flow beyond immutable storage support.
- Extended audit integrity proofs and cryptographic chaining.

## Complexity Tracking

No constitution violations or exceptional complexity required for this feature.
