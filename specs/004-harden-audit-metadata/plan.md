# Implementation Plan: Foundation Hardening & Audit Metadata

**Branch**: `004-harden-audit-metadata` | **Date**: 2026-03-22 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-harden-audit-metadata/spec.md`

## Summary

Feature 3.1 hardens the current event-sourced foundation by introducing consistent
event trace metadata (`correlation_id`, `causation_id`) through real persistence
paths, explicit `AgentSession` model-version guards, clearer aggregate lifecycle
state readability, and documented/tested optimistic-concurrency loser behavior as
reload → replay → re-evaluate. The plan preserves existing architecture and scope.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `asyncpg`, `pydantic`, `pytest`, `pytest-asyncio`  
**Storage**: PostgreSQL (existing EventStore tables `events`, `event_streams`, `outbox`)  
**Testing**: `pytest` with unit and real PostgreSQL-backed integration tests  
**Target Platform**: Local and CI Python runtime with PostgreSQL access  
**Project Type**: Single backend project (event store + domain aggregates + handlers)  
**Performance Goals**: Maintain current optimistic concurrency guarantees with no additional write amplification beyond metadata enrichment  
**Constraints**: Backward-compatible hardening only; no deferred-scope implementation; no fake execution evidence  
**Scale/Scope**: Focused hardening across existing core files and tests only

## Baseline Review Findings (Pre-Design)

- `EventStore` already persists event-level JSON metadata and supports atomic
  cross-stream writes through `append_to_streams_atomic`.
- Current handlers append real domain events but do not consistently enforce
  command-level trace metadata propagation.
- `AgentSession` currently enforces context-first completion but does not track an
  explicit model-version assumption for completion guards.
- `LoanApplication` and `AgentSession` lifecycle state is functional but can be made
  clearer with minimal derived/explicit state semantics.
- Existing concurrency test validates one-winner/one-loser storage behavior, but
  loser-side operational handling (reload → replay → re-evaluate) is not yet
  explicitly documented/tested as handler behavior.

## Design Decisions

### Metadata Design Decisions

1. Introduce a normalized trace metadata shape with required
   `correlation_id` and `causation_id` per appended event.
2. Define metadata ingress at handler/command boundary and ensure all emitted
   events in a command flow receive consistent trace metadata.
3. Keep persistence schema unchanged; use existing event `metadata` JSONB path.

### Model-Version Guard Strategy

1. Track `AgentSession` model-version context from context-load events.
2. Enforce completion guard checks against explicit model-version assumptions.
3. Preserve backward compatibility for legacy historical streams while preventing
   ambiguous new completion flows.

### Lifecycle/State Refinement Strategy

1. Keep existing aggregates and event catalog unchanged.
2. Improve lifecycle readability via explicit/derived state semantics and guard
   naming clarity in `LoanApplication` and `AgentSession`.
3. Avoid new final-scope aggregates or orchestration complexity.

### Retry/Re-evaluate Behavior Design

1. Explicitly define loser-side behavior for `OptimisticConcurrencyError` as:
   reload latest history → replay aggregate state → re-evaluate command validity.
2. Disallow blind retries that simply bump `expected_version`.
3. Add test coverage and docs that prove this behavior.

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: All behavior remains derived from persisted event history via EventStore.
- [x] **No Fake Execution**: Evidence is defined as real test execution and persisted outcomes only.
- [x] **Domain Logic Enforcement**: Model-version and lifecycle guards remain in aggregates/handlers.
- [x] **Structure & Submission Fidelity**: Work is constrained to existing foundational files and tests.
- [x] **CQRS Discipline**: No projection authority or read-side truth path is introduced.
- [x] **Real Testing**: Unit + integration tests are planned for metadata, guards, and loser re-evaluation.
- [x] **Honest Presentation**: Documentation distinguishes implemented hardening from deferred scope.
- [x] **History-Preserving Evolution**: No historical event rewrite; compatibility-focused refinements only.
- [x] **Tradeoff Rule**: Plan favors correctness and traceability over convenience retries.

## Project Structure

### Documentation (this feature)

```text
specs/004-harden-audit-metadata/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── hardening-audit-metadata-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── models/
│   └── events.py
├── event_store.py
├── aggregates/
│   ├── loan_application.py
│   └── agent_session.py
└── commands/
    ├── models.py
    └── handlers.py

tests/
├── fixtures/
│   ├── domain_events.py
│   └── postgres.py
├── integration/
│   └── test_command_handlers_integration.py
├── unit/
│   ├── test_agent_session.py
│   └── test_loan_application.py
└── test_concurrency.py

DOMAIN_NOTES.md
README.md
```

**Structure Decision**: Maintain the existing single-project backend layout and
apply narrow hardening changes only to current core models, aggregates, handlers,
and tests.

## Phased Plan

### Phase 0: Research

- Finalize metadata propagation approach and backward-compatibility strategy.
- Finalize model-version guard rules for session completion.
- Finalize loser-side retry/re-evaluate operational pattern.

### Phase 1: Design + Contracts

- Define domain data model additions/refinements for metadata and guard context.
- Define internal contracts for metadata propagation and loser-side handling.
- Produce quickstart with verification flow and acceptance checks.

### Phase 2: Task Planning (next command)

- Break implementation into small, test-first tasks covering:
  metadata persistence, model-version guard enforcement, lifecycle clarity,
  concurrency loser re-evaluation tests, and docs updates.

## Post-Design Constitution Re-check

- [x] Event truth remains primary and unchanged.
- [x] No fake execution paths or fabricated evidence are introduced.
- [x] Business rules remain in aggregates/handlers.
- [x] Scope discipline is preserved (no deferred-scope components added).

## Implementation Verification (Completed)

### Implemented hardening scope

- Event metadata hardening completed across model/event-store/handler paths.
- Handler metadata propagation completed for single-stream and dual-stream command flows.
- AgentSession model-version tracking and completion guard enforcement completed.
- LoanApplication and AgentSession lifecycle readability refinements completed.
- Concurrency loser correctness path implemented as reload → replay → re-evaluate,
  with explicit no-blind-retry behavior.

### Real test evidence

- Unit hardening suite: `18 passed`
- Integration hardening suite: `10 passed`
- Full suite: `30 passed`

### Deferred-scope verification

No accidental implementation introduced for:

- ComplianceRecord
- AuditLedger
- projections/read-model expansion
- MCP
- Streamlit
- LangGraph
- upcasting implementation
- integrity subsystem

### Final constitution compliance re-check

- [x] Event store remains primary source of truth.
- [x] No fake execution/evidence paths introduced.
- [x] Domain rules remain in aggregates/handlers.
- [x] Scope discipline maintained to foundation hardening only.

## Complexity Tracking

No constitution violations requiring exception handling.
