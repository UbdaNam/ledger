# Implementation Plan: System Verification & Readiness

**Branch**: `003-system-verification-readiness` | **Date**: 2026-03-21 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-system-verification-readiness/spec.md`

## Summary

Feature 3 finalizes interim submission readiness by adding a real PostgreSQL-backed
optimistic concurrency proof (`tests/test_concurrency.py`), validating existing
Feature 1/2 correctness-critical paths (including cross-stream atomic append), and
completing reviewer-facing documentation (`README.md`, `DOMAIN_NOTES.md`,
architecture-notes source) with explicit implemented-vs-deferred scope boundaries.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `asyncpg`, `pydantic`, `pytest`, `pytest-asyncio`  
**Storage**: PostgreSQL (real DB required for proof and integration tests)  
**Testing**: `pytest` test suite with async tests and real DB connections  
**Target Platform**: Local developer environment + CI runner with PostgreSQL access  
**Project Type**: Single-project backend repository (event store + domain slice + docs)  
**Performance Goals**: Deterministic concurrency proof where exactly one of two same-version writes succeeds; no partial writes  
**Constraints**: No fake execution/proof; no duplicate proof path outside EventStore; interim scope only  
**Scale/Scope**: One readiness feature touching concurrency test, reviewer docs, and interim architecture/readiness evidence

## Baseline Validation of Existing Features (Pre-Work)

- Feature 1 EventStore validated as current source of truth in `src/event_store.py`.
- Feature 2 command/aggregate flow validated in `src/commands/handlers.py`,
  `src/aggregates/loan_application.py`, and `src/aggregates/agent_session.py`.
- Cross-stream atomic append path confirmed present via `append_to_streams_atomic`.
- Acceptance note (T003): `handle_credit_analysis_completed` in `src/commands/handlers.py`
  invokes `append_to_streams_atomic`, and `EventStore.append_to_streams_atomic` performs
  lock-ordered stream locking plus writes in one transaction, preserving cross-stream
  all-or-nothing behavior.
- Existing Feature 2 tests currently pass against real DB.
- Baseline documentation gap addressed in Phase 2: `DOMAIN_NOTES.md` now exists
  and is ready for final scope refinement in later phases.

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Concurrency and readiness claims are tied to persisted event history via EventStore operations.
- [x] **No Fake Execution**: Plan requires only real PostgreSQL-backed test outcomes and prohibits fabricated evidence.
- [x] **Domain Logic Enforcement**: Existing aggregate/handler invariants are reused and verified rather than bypassed.
- [x] **Structure & Submission Fidelity**: Required interim deliverables are explicitly scoped (`tests/test_concurrency.py`, README, pyproject verification, `DOMAIN_NOTES.md`, architecture notes).
- [x] **CQRS Discipline**: No projection-as-truth changes; write-side proof remains append/replay based.
- [x] **Real Testing**: Concurrency proof and persisted-state assertions run on actual DB path.
- [x] **Honest Presentation**: Architecture and readiness docs map to implemented code only.
- [x] **History-Preserving Evolution**: No historical rewrite; verification-only feature.
- [x] **Tradeoff Rule**: Prioritizes correctness/reproducibility over convenience shortcuts.

## Concurrency Proof Design (tests/test_concurrency.py)

### Stream Seeding Approach

1. Create unique stream id (e.g., `loan:concurrency-{uuid}`) per test run.
2. Seed stream with one known event using `expected_version=0` to establish deterministic baseline at version `1`.
3. Read stream version from EventStore to confirm seed baseline before concurrency race.

### Concurrent Execution Approach

1. Build two append coroutines targeting the same stream, both with identical `expected_version=1`.
2. Use `asyncio.gather(..., return_exceptions=True)` to start both paths concurrently.
3. Capture each result/exception without masking failures.

### Required Assertions

- Exactly one append path succeeds.
- Exactly one path fails with `OptimisticConcurrencyError`.
- Persisted stream event count equals seed event + one successful concurrent event.
- Final stream version equals `2`.
- Stream positions are contiguous and deterministic (`1`, `2`).
- Persisted event payload/metadata reflects only committed writes.

### Anti-Gap Rule

- Test must call real `EventStore.append` only (no monkeypatch/mock/fake repository).

## Documentation Completion Plan

### README.md Finalization

- Add complete reviewer flow:
  1. prerequisites (Python, uv/pip workflow, PostgreSQL)
  2. dependency install commands
  3. `DATABASE_URL` configuration
  4. schema application command/path
  5. full test suite command
  6. isolated concurrency proof command (`tests/test_concurrency.py`)
  7. expected reproducible outcome description

### pyproject.toml Verification

- Validate runtime/dev dependencies match executed tests.
- Confirm pytest configuration aligns with repository layout.
- Add missing dependencies only if required by new test/docs workflow.

### DOMAIN_NOTES.md Refinement

- Create/update to include:
  - event-sourced architecture truth path
  - aggregate boundaries (`LoanApplication`, `AgentSession`)
  - command-handler boundaries and atomic cross-stream append
  - interim implemented scope summary
  - deferred final-scope items list

### Architecture-Diagram-Ready Notes

- Provide concrete architecture notes source file (or dedicated section) listing:
  - component nodes (EventStore, Aggregates, Command Handlers, PostgreSQL tables, Tests)
  - write/read flows with directionality
  - evidence mapping to repository files/tests

## Repository Readiness Checklist (Feature 3)

- [x] Real DB-backed concurrency proof added and reproducible.
- [x] Feature 1/2 critical fixes verified intact (source-of-truth + atomic append).
- [x] README reviewer-run workflow complete and accurate.
- [x] `pyproject.toml` verified against real commands.
- [x] `DOMAIN_NOTES.md` aligned to actual implementation and deferred scope.
- [x] Architecture notes ready for interim diagram generation.
- [x] No out-of-scope implementation introduced.
- [x] Evidence references real execution only.

## Phase 5 Verification Records (T024-T026)

### Required interim file presence/alignment (T024)

- `tests/test_concurrency.py`: present and passing in real DB runs.
- `README.md`: updated with reproducible reviewer workflow and expected outcomes.
- `pyproject.toml`: dependency/test configuration aligned to executed commands.
- `DOMAIN_NOTES.md`: refined to implemented architecture + explicit deferred scope.
- `specs/003-system-verification-readiness/architecture-notes.md`: added with component and flow traceability.

### Deferred-scope non-implementation validation (T024)

No accidental implementation of deferred items was introduced:

- ComplianceRecord
- AuditLedger
- projections/read-model expansion
- MCP interfaces
- Streamlit
- LangGraph
- upcasting
- integrity layer/dashboard

### No-fake-execution/no-fake-proof compliance (T025)

All acceptance claims reference real command execution and observed outcomes recorded in
`specs/003-system-verification-readiness/quickstart.md`. No fabricated logs, screenshots,
or simulated outputs are used.

### Interim readiness decision (T026)

Decision: **GO**

Rationale:

1. Concurrency proof is implemented and reproducible on real PostgreSQL.
2. Feature 2 critical paths (including atomic cross-stream behavior) re-validated.
3. Reviewer-facing docs and architecture notes are complete and aligned with code.
4. Evidence is real and traceable; deferred scope remains unimplemented.

## Deferred Scope List (Must Remain Deferred)

- ComplianceRecord
- AuditLedger
- projection processors/read-model expansion
- MCP interfaces
- Streamlit presentation app
- LangGraph orchestration
- upcasting implementation
- integrity subsystem/dashboard

## Project Structure

### Documentation (this feature)

```text
specs/003-system-verification-readiness/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── readiness-verification-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── event_store.py
├── commands/
│   ├── handlers.py
│   └── models.py
└── aggregates/
    ├── loan_application.py
    └── agent_session.py

tests/
├── test_concurrency.py
├── integration/
└── unit/

README.md
pyproject.toml
DOMAIN_NOTES.md
```

**Structure Decision**: Keep existing single-project layout and add only minimal
Feature 3 artifacts required for interim proof and readiness presentation.

## Post-Design Constitution Re-check

- [x] Source-of-truth proof path remains EventStore + persisted events.
- [x] Concurrency design uses real DB transactions and explicit persisted-state assertions.
- [x] Deliverable set is presentable, reproducible, and scoped to interim needs.

## Final Constitution Compliance Re-check (T029)

- [x] Event truth preserved (EventStore + persisted history remains authoritative).
- [x] No fake execution/proof (all evidence tied to real runs).
- [x] Presentable delivery (README, DOMAIN_NOTES, architecture notes, plan/quickstart evidence aligned).

## Complexity Tracking

No constitution violations requiring exception handling.
