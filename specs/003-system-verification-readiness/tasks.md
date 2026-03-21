# Tasks: System Verification & Readiness

**Input**: Design documents from /specs/003-system-verification-readiness/
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/readiness-verification-contract.md, quickstart.md

**Tests**: This feature explicitly requires real PostgreSQL-backed tests, including a reproducible concurrency proof.

**Organization**: Tasks are grouped by user story while preserving required phase separation: review/validation, concurrency proof, documentation readiness, and final evidence verification.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable (different files, no dependency on incomplete tasks)
- **[Story]**: User story mapping label (`[US1]`, `[US2]`, `[US3]`)
- Every task includes a concrete file path

## Phase 1: Setup (Review & Validation of Existing Interim Implementation)

**Purpose**: Validate Feature 1/2 baseline integrity and identify inconsistencies before adding Feature 3 work.

- [x] T001 Review Feature 1 EventStore invariants (real PostgreSQL path, optimistic concurrency checks, outbox writes) and record findings in specs/003-system-verification-readiness/quickstart.md
- [x] T002 Review Feature 2 domain/handler path (real persistence, aggregate replay flow) and record findings in specs/003-system-verification-readiness/quickstart.md
- [x] T003 Verify cross-stream atomicity path (`append_to_streams_atomic`) is still active in src/event_store.py and record acceptance note in specs/003-system-verification-readiness/plan.md
- [x] T004 Audit interim documentation consistency versus implementation (README.md, specs/001-event-store-core/quickstart.md, specs/002-minimum-domain-slice/quickstart.md) and log inconsistencies in specs/003-system-verification-readiness/quickstart.md

**Checkpoint**: Existing implementation is validated and any inconsistencies are explicitly listed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create required shared artifacts and fixture support for reproducible real-DB concurrency proof.

**⚠️ CRITICAL**: No user story implementation starts before this phase completes.

- [x] T005 Create/initialize Feature 3 concurrency test module scaffold in tests/test_concurrency.py
- [x] T006 Add or refine reusable PostgreSQL test fixture support for real DB concurrency runs in tests/fixtures/postgres.py
- [x] T007 [P] Add/verify reusable base event helper for deterministic stream seeding in tests/fixtures/domain_events.py
- [x] T008 Create DOMAIN_NOTES baseline file with placeholder-free section headers for architecture, current scope, deferred scope, and evidence links in DOMAIN_NOTES.md

**Checkpoint**: Real-DB fixture paths and required interim docs exist with no unresolved placeholders.

---

## Phase 3: User Story 1 - Prove Real Concurrency Safety (Priority: P1) 🎯 MVP

**Goal**: Implement a real PostgreSQL-backed concurrency proof demonstrating one winner and one `OptimisticConcurrencyError` loser for same-version concurrent writes.

**Independent Test**: Run tests/test_concurrency.py against real PostgreSQL and verify one success, one `OptimisticConcurrencyError`, and correct persisted final stream state.

### Tests for User Story 1

- [x] T009 [P] [US1] Implement deterministic stream seeding setup with UUID-based unique stream id and baseline version assertion in tests/test_concurrency.py
- [x] T010 [P] [US1] Implement explicitly separated concurrency test phases (setup seeding, concurrent execution via `asyncio.gather`, assertion phase) in tests/test_concurrency.py
- [x] T011 [P] [US1] Add behavior-focused test naming and assertions for exactly one success and exactly one `OptimisticConcurrencyError` in tests/test_concurrency.py
- [x] T012 [P] [US1] Add persisted-state assertions using fresh real EventStore reads (no cached results): correct event count, final stream version/positions, no partial persistence from failed write, and final stream state reflects only the successful write in tests/test_concurrency.py

### Implementation for User Story 1

- [x] T013 [US1] Ensure concurrency proof uses only real EventStore append/load paths with no mocked persistence and no duplicate proof logic outside EventStore path in tests/test_concurrency.py
- [x] T014 [US1] Add acceptance evidence notes for concurrency proof reproducibility in specs/003-system-verification-readiness/quickstart.md

**Checkpoint**: Real DB concurrency proof is implemented and independently reproducible.

---

## Phase 4: User Story 2 - Documentation and Submission Readiness (Priority: P2)

**Goal**: Finalize reviewer-facing documentation so setup, execution, and concurrency verification are complete and accurate.

**Independent Test**: A reviewer can follow README instructions to install dependencies, configure PostgreSQL, apply schema, run tests, and reproduce concurrency proof.

### Tests for User Story 2

- [x] T015 [P] [US2] Add documentation acceptance checklist for reviewer reproducibility in specs/003-system-verification-readiness/quickstart.md

### Implementation for User Story 2

- [x] T016 [US2] Finalize README reviewer flow with explicit Python environment setup, PostgreSQL setup/config, schema application steps, full test suite command, concurrency-proof-specific command, and expected concurrency behavior/output in README.md
- [x] T017 [US2] Verify and complete dependency/test configuration alignment with actual repository commands in pyproject.toml
- [x] T018 [US2] Refine DOMAIN_NOTES to describe only currently implemented behavior (event-sourced architecture, aggregate boundaries, interim scope) and clearly separate deferred scope without presenting unimplemented features as existing in DOMAIN_NOTES.md
- [x] T019 [US2] Add architecture-diagram-ready interim notes with component map and flow traceability in specs/003-system-verification-readiness/architecture-notes.md
- [x] T020 [US2] Record explicit deferred scope list (ComplianceRecord, AuditLedger, projections, MCP, Streamlit, LangGraph, upcasting, integrity, dashboard) in DOMAIN_NOTES.md

**Checkpoint**: Documentation is complete, placeholder-free, and aligned with runnable repository behavior.

---

## Phase 5: User Story 3 - Evidence and Final Verification (Priority: P3)

**Goal**: Record real acceptance evidence and validate interim submission readiness with no fake proofs.

**Independent Test**: Run the defined test/documentation commands and verify all required interim files and evidence links match actual implementation.

### Tests for User Story 3

- [x] T021 [P] [US3] Run full targeted verification suite including tests/test_concurrency.py and record real command outputs/results for concurrency proof in specs/003-system-verification-readiness/quickstart.md
- [x] T022 [P] [US3] Re-validate Feature 2 critical fixes (real persistence + cross-stream atomicity) via existing integration tests and record outcomes in specs/003-system-verification-readiness/quickstart.md
- [x] T030 [P] [US3] [NEW] Perform clean-environment reproducibility verification (fresh database, dependency install, schema apply, full tests) and record that no undocumented manual steps are required in specs/003-system-verification-readiness/quickstart.md

### Implementation for User Story 3

- [x] T023 [US3] Record interim acceptance evidence mapping every claim to real executed commands/results and explicitly prohibit fabricated logs/screenshots/simulated outputs in specs/003-system-verification-readiness/quickstart.md
- [x] T024 [US3] Verify required interim file presence/alignment (`tests/test_concurrency.py`, README.md, pyproject.toml, DOMAIN_NOTES.md, architecture notes) and validate no accidental implementation of deferred items (ComplianceRecord, AuditLedger, projections, MCP, Streamlit, LangGraph, upcasting, integrity layer) in specs/003-system-verification-readiness/plan.md
- [x] T025 [US3] Add explicit no-fake-execution/no-fake-proof compliance statement backed by real evidence references (command + result mapping) in specs/003-system-verification-readiness/plan.md
- [x] T026 [US3] Perform final interim submission readiness check and record Go/No-Go decision in specs/003-system-verification-readiness/plan.md

**Checkpoint**: Real evidence is recorded and interim submission readiness is explicitly verified.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final consistency and cleanup required for a reviewable interim submission.

- [x] T027 [P] Reconcile any Feature 1/2 doc inconsistencies discovered in T004 and apply minimal correctness updates in specs/001-event-store-core/quickstart.md and specs/002-minimum-domain-slice/quickstart.md
- [x] T028 [P] Validate all Feature 3 artifacts are placeholder-free and consistent (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/readiness-verification-contract.md`, `quickstart.md`, `tasks.md`) in specs/003-system-verification-readiness/
- [x] T029 Re-run constitution compliance check (event truth, no fake execution, presentable delivery) and record final pass in specs/003-system-verification-readiness/plan.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies
- **Phase 2 (Foundational)**: Depends on Phase 1; blocks all user stories
- **Phase 3 (US1)**: Depends on Phase 2
- **Phase 4 (US2)**: Depends on Phase 2 and can proceed after US1 proof baseline is defined
- **Phase 5 (US3)**: Depends on Phase 3 and Phase 4 completion
- **Phase 6 (Polish)**: Depends on all prior phases

### User Story Dependencies

- **US1 (P1)**: Depends on foundational fixture/doc scaffolding
- **US2 (P2)**: Depends on foundational scaffolding and uses US1 proof command/results for README accuracy
- **US3 (P3)**: Depends on US1 proof + US2 docs to produce final evidence and readiness decision

### Within Each User Story

- Write/define test evidence first
- Implement or refine code/docs
- Execute real validation commands
- Record acceptance evidence in feature docs

---

## Parallel Execution Examples

### User Story 1 (US1)

- Run in parallel: T009, T010, T011, T012
- Then run sequentially: T013 → T014

### User Story 2 (US2)

- Run in parallel: T015, T019, T020
- Then run sequentially: T016 → T017 → T018

### User Story 3 (US3)

- Run in parallel: T021, T022, T030
- Then run sequentially: T023 → T024 → T025 → T026

---

## Implementation Strategy

### MVP First (Concurrency Proof First)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1) for real concurrency proof.
3. Validate one-success/one-failure persisted-state acceptance outcomes.

### Incremental Delivery

1. Deliver concurrency proof (US1).
2. Finalize reproducible docs (US2).
3. Complete evidence and readiness gate (US3).
4. Run polish checks before submission.

### Explicit Deferred Scope (Must Remain Out)

- ComplianceRecord
- AuditLedger
- projections/read-model expansion
- MCP interfaces
- Streamlit
- LangGraph
- upcasting
- integrity subsystem/dashboard

---

## Notes

- Tasks are scoped to interim verification and readiness only.
- No fabricated logs/screenshots/simulated outcomes are allowed.
- Any required cleanup for interim correctness is included explicitly in Phase 6.
