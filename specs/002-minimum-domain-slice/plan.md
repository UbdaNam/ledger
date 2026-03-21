# Implementation Plan: Minimum Domain Slice

**Branch**: `002-minimum-domain-slice` | **Date**: 2026-03-21 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-minimum-domain-slice/spec.md`

## Summary

Feature 2 introduces the first domain behavior on top of the completed event store core.
It adds two event-sourced aggregates (`LoanApplication`, `AgentSession`) and minimal
command handlers (`handle_submit_application`, `handle_credit_analysis_completed`).
Handlers remain thin: load persisted history, replay aggregates, validate rules, produce
domain events, and append through the real PostgreSQL-backed event store.

## Technical Context

**Language/Version**: Python 3.12  
**Primary Dependencies**: existing Feature 1 stack (`asyncpg`, `pydantic`) + Python standard library dataclasses/typing for aggregate logic  
**Storage**: Reuse Feature 1 PostgreSQL event store (`events`, `event_streams`, `outbox`)  
**Testing**: `pytest`, `pytest-asyncio` (unit + integration against real PostgreSQL)  
**Target Platform**: Local dev + CI runner with PostgreSQL access  
**Project Type**: Backend domain module layered on event store core  
**Performance Goals**: Deterministic replay and rule validation for single-command flows; no non-deterministic state mutation paths  
**Constraints**: Minimum domain slice only; no projections/MCP/Streamlit/LangGraph/integrity/dashboard; no fabricated replay state or fake command success  
**Scale/Scope**: Two aggregates + two handlers + tests proving replay and persistence-backed command flow

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

### Pre-Phase 0 Gate

- [x] **Event-Sourced Truth First**: Aggregate state is derived exclusively from persisted event history.
- [x] **No Fake Execution**: Handler outcomes require real replay + real append path through event store.
- [x] **Domain Logic Enforcement**: Business rules live in aggregates and handler validation; not transport/UI glue.
- [x] **Structure & Submission Fidelity**: Required files are preserved exactly:
  - `src/aggregates/loan_application.py`
  - `src/aggregates/agent_session.py`
  - `src/commands/handlers.py`
- [x] **CQRS Discipline**: Write-side event emission only; no projection truth paths introduced.
- [x] **Real Testing**: Integration tests run handlers against real event store persistence.
- [x] **Honest Presentation**: No presentation/orchestration layers introduced.
- [x] **History-Preserving Evolution**: Reuse immutable event history model from Feature 1.
- [x] **Tradeoff Rule**: Prioritize replay correctness and traceability over abstraction breadth.

### Post-Phase 1 Re-check

- [x] Event catalog and aggregate apply methods remain minimum and deterministic.
- [x] Handler flow is thin and atomic (load → replay → validate → emit → append).
- [x] Scope boundaries explicitly defer compliance/audit/projection/orchestration layers.

## Project Structure

### Documentation (this feature)

```text
specs/002-minimum-domain-slice/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── domain-command-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── aggregates/
│   ├── loan_application.py
│   └── agent_session.py
├── commands/
│   └── handlers.py
├── event_store.py
└── models/
    └── events.py

tests/
├── unit/
│   ├── test_loan_application.py
│   ├── test_agent_session.py
│   └── test_command_handlers_unit.py
└── integration/
    └── test_command_handlers_integration.py
```

**Structure Decision**: Extend existing single-project Python structure from Feature 1.
New folders are limited to required domain slice (`aggregates`, `commands`) plus tests.

## Minimum Event Catalog (Feature 2)

- `loan.application_submitted`
- `loan.credit_analysis_completed`
- `agent.session_context_loaded`
- `agent.credit_analysis_completed`

Event payloads remain minimal and explicit for this slice only.

## Aggregate Responsibilities

### LoanApplication

- Replay persisted loan events in stream order.
- Track minimum state: `application_id`, submission status, credit analysis status.
- Enforce minimum transitions:
  - submission accepted once in valid initial state
  - credit-analysis completion only after submission

### AgentSession

- Replay persisted session events in stream order.
- Track minimum state: `session_id`, context readiness, analysis completion marker.
- Enforce context-first rule:
  - reject credit-analysis completion unless context-loaded event exists.

## Replay / Apply Strategy

- Each aggregate exposes explicit replay entrypoint and event `apply_*` methods.
- Unknown event types are handled deterministically (ignore or explicit domain error per contract).
- No mutable backing store rows define aggregate truth; replay from event history is authoritative.

## Command Handler Flow

### `handle_submit_application`

1. Resolve stream identifiers.
2. Load persisted stream history from event store.
3. Replay `LoanApplication` aggregate.
4. Validate submission rules.
5. Build domain event list.
6. Append via event store with `expected_version`.
7. Return command result derived from persisted append outcome.

### `handle_credit_analysis_completed`

1. Load loan and session stream histories.
2. Replay `LoanApplication` + `AgentSession`.
3. Validate context-first and lifecycle preconditions.
4. Build completion events.
5. Append via event store with expected versions.
6. Return success only after persisted append.

## Testing Strategy

- **Unit tests (aggregates)**
  - `LoanApplication` replay, valid transitions, invalid transition rejection.
  - `AgentSession` replay and context-first enforcement.
- **Unit tests (handlers)**
  - Validation logic and produced events for valid/invalid command inputs.
- **Integration tests (real event store)**
  - Run handlers against real PostgreSQL-backed event store.
  - Verify persisted events and replayed outcomes from stored history.
  - Confirm invalid commands produce no unauthorized event append.

## Deferred Work (Out of Scope for Feature 2)

- ComplianceRecord and AuditLedger domains.
- Projection processors/read models.
- MCP interfaces.
- Streamlit dashboards.
- LangGraph orchestration logic.
- Upcasting/integrity subsystems.

## Complexity Tracking

No constitution violations or justified complexity exceptions identified.

## Post-Implementation Validation (2026-03-21)

### Execution Evidence

- Implemented minimum event catalog and in-scope domain files only:
  - `src/aggregates/loan_application.py`
  - `src/aggregates/agent_session.py`
  - `src/commands/handlers.py`
  - `src/models/domain_event_types.py`
  - `src/commands/models.py`
- Implemented required unit and integration tests:
  - `tests/unit/test_loan_application.py`
  - `tests/unit/test_agent_session.py`
  - `tests/unit/test_command_handlers_unit.py`
  - `tests/integration/test_command_handlers_integration.py`
- Added shared test helpers:
  - `tests/fixtures/domain_events.py`
  - `tests/fixtures/postgres.py`
- Validation run result:
  - `13 passed`

### Constitution Re-check Results

- [x] Event-sourced source-of-truth preserved (replay from persisted events only)
- [x] No fake execution (handler success based on real append results)
- [x] Domain rules enforced in aggregates and thin handlers
- [x] Real testing completed against PostgreSQL-backed event store
- [x] Submission fidelity maintained for required Feature 2 files

### Deferred Scope Confirmation

The following remain intentionally unimplemented in Feature 2:

- ComplianceRecord
- AuditLedger
- Projection processors/read models
- MCP interfaces
- Streamlit dashboard/UI
- LangGraph orchestration
- Upcasting mechanisms
- Integrity subsystem/dashboard behavior
