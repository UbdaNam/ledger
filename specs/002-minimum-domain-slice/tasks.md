# Tasks: Minimum Domain Slice

**Input**: Design documents from /specs/002-minimum-domain-slice/
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/domain-command-contract.md, quickstart.md

**Tests**: This feature explicitly requires unit and real PostgreSQL integration tests.

**Organization**: Tasks are grouped by user story, with explicit ordering constraints from the request: minimum event catalog → loan aggregate → agent aggregate → handlers.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable (different files, no dependency on incomplete tasks)
- **[Story]**: User story mapping label (`[US1]`, `[US2]`, `[US3]`)
- Every task includes a concrete file path

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create Feature 2 module layout and test scaffolding entrypoints.

- [x] T001 Create aggregate package initialization in src/aggregates/**init**.py
- [x] T002 Create command package initialization in src/commands/**init**.py
- [x] T003 [P] Create domain test package initialization in tests/unit/**init**.py and tests/integration/**init**.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared domain vocabulary and fixtures before story implementation.

**⚠️ CRITICAL**: No user story implementation starts before this phase completes.

- [x] T004 Implement minimum event catalog constants (`loan.application_submitted`, `loan.credit_analysis_completed`, `agent.session_context_loaded`, `agent.credit_analysis_completed`) in src/models/domain_event_types.py
- [x] T005 Implement command DTOs (`SubmitApplicationCommand`, `CreditAnalysisCompletedCommand`) and command result model in src/commands/models.py
- [x] T006 [P] Add shared domain event factory helpers for tests in tests/fixtures/domain_events.py
- [x] T007 [P] Add PostgreSQL integration fixture helpers for handler tests in tests/fixtures/postgres.py

**Checkpoint**: Event catalog and shared command/test foundations are complete.

---

## Phase 3: User Story 1 - Submit Application Through Domain Rules (Priority: P1) 🎯 MVP Core Rule Slice

**Goal**: Build deterministic replay + lifecycle validation for `LoanApplication`.

**Independent Test**: Replaying loan events from `loan.application_submitted` and `loan.credit_analysis_completed` yields deterministic `LoanApplication` state and lifecycle rejections.

### Tests for User Story 1

- [x] T008 [P] [US1] Add empty-stream and submission replay tests in tests/unit/test_loan_application.py
- [x] T009 [P] [US1] Add invalid lifecycle transition tests (duplicate submission, credit analysis before submission) in tests/unit/test_loan_application.py

### Implementation for User Story 1

- [x] T010 [US1] Implement `LoanApplication` state model, replay entrypoint, and apply methods in src/aggregates/loan_application.py
- [x] T011 [US1] Implement `LoanApplication` domain validation/error emission helpers for submission and credit-analysis transitions in src/aggregates/loan_application.py

**Checkpoint**: Loan domain rules are enforced by aggregate replay and unit tests.

---

## Phase 4: User Story 2 - Enforce Context-First Credit Analysis Completion (Priority: P2)

**Goal**: Build deterministic replay + context-first validation for `AgentSession`.

**Independent Test**: Replaying agent session history enforces that analysis completion is rejected without prior context-loaded event.

### Tests for User Story 2

- [x] T012 [P] [US2] Add empty-stream and context-loaded replay tests in tests/unit/test_agent_session.py
- [x] T013 [P] [US2] Add context-first rejection and duplicate completion rejection tests in tests/unit/test_agent_session.py

### Implementation for User Story 2

- [x] T014 [US2] Implement `AgentSession` state model, replay entrypoint, and apply methods in src/aggregates/agent_session.py
- [x] T015 [US2] Implement `AgentSession` validation/error helpers enforcing context-first transitions in src/aggregates/agent_session.py

**Checkpoint**: Agent session context-first rules are enforced by aggregate replay and unit tests.

---

## Phase 5: User Story 3 - Persistence-Backed Domain Replay Confidence (Priority: P3)

**Goal**: Implement thin handlers and prove persistence-backed command behavior against real PostgreSQL EventStore.

**Independent Test**: Execute handlers end-to-end with real event store, verify persisted events, and replay resulting aggregates from stored history.

### Tests for User Story 3

- [x] T016 [P] [US3] Add submit-command handler unit tests (valid path + invalid path no-append behavior via real event store) in tests/unit/test_command_handlers_unit.py
- [x] T017 [P] [US3] Add credit-analysis-completed handler unit tests (context-missing rejection + valid path) in tests/unit/test_command_handlers_unit.py
- [x] T018 [P] [US3] Add integration test for `handle_submit_application` with real PostgreSQL persistence assertions in tests/integration/test_command_handlers_integration.py
- [x] T019 [P] [US3] Add integration test for `handle_credit_analysis_completed` with dual-stream replay and persisted-event assertions in tests/integration/test_command_handlers_integration.py

### Implementation for User Story 3

- [x] T020 [US3] Implement shared handler utility functions for stream id resolution, expected version loading, and aggregate replay orchestration in src/commands/handlers.py
- [x] T021 [US3] Implement `handle_submit_application` flow (load → replay → validate → emit → append) in src/commands/handlers.py
- [x] T022 [US3] Implement `handle_credit_analysis_completed` flow (load loan+session → replay → validate context-first → emit → append) in src/commands/handlers.py
- [x] T023 [US3] Implement handler-level domain error mapping and returned command result shape in src/commands/handlers.py

**Checkpoint**: Handlers are thin, deterministic, and validated by unit + real DB integration tests.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final verification, scope guards, and delivery evidence.

- [x] T024 [P] Record Feature 2 acceptance run results and replay evidence in specs/002-minimum-domain-slice/quickstart.md
- [x] T025 [P] Document explicit deferred scope confirmation (ComplianceRecord, AuditLedger, projections, MCP, Streamlit, LangGraph, upcasting, integrity, dashboard) in specs/002-minimum-domain-slice/plan.md
- [x] T026 Re-run constitution alignment checks and record pass evidence in specs/002-minimum-domain-slice/plan.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies
- **Phase 2 (Foundational)**: Depends on Phase 1; blocks all story phases
- **Phase 3 (US1)**: Depends on Phase 2
- **Phase 4 (US2)**: Depends on Phase 2 and can run after/alongside US1
- **Phase 5 (US3)**: Depends on Phase 3 and Phase 4 because handlers rely on both aggregates
- **Phase 6 (Polish)**: Depends on completion of desired story phases

### User Story Dependencies

- **US1 (P1)**: Depends only on Foundational phase
- **US2 (P2)**: Depends only on Foundational phase
- **US3 (P3)**: Depends on US1 + US2 aggregate completion for dual-aggregate handler flows

### Ordered Implementation Constraint (Requested)

1. Minimum event catalog in src/models/domain_event_types.py (T004)
2. Loan aggregate in src/aggregates/loan_application.py (T010-T011)
3. Agent aggregate in src/aggregates/agent_session.py (T014-T015)
4. Handlers in src/commands/handlers.py (T020-T023)

### Within Each User Story

- Write listed tests first and confirm failure
- Implement aggregate/handler logic
- Re-run story tests to pass
- Record evidence in quickstart/plan docs

---

## Parallel Execution Examples

### User Story 1 (US1)

- Run in parallel: T008 and T009
- Then run sequentially: T010 → T011

### User Story 2 (US2)

- Run in parallel: T012 and T013
- Then run sequentially: T014 → T015

### User Story 3 (US3)

- Run in parallel: T016, T017, T018, T019
- Then run sequentially: T020 → T021 → T022 → T023

---

## Implementation Strategy

### MVP Scope Suggestion

- MVP for domain behavior confidence: complete Phase 1, Phase 2, Phase 3, Phase 4, then minimum Phase 5 handler flow (`T020`-`T022`) and integration proof (`T018`, `T019`).

### Incremental Delivery

1. Deliver replay-safe aggregates first (US1 + US2)
2. Add thin handlers and verify persistence behavior (US3)
3. Finish with cross-cutting documentation and constitution evidence (Phase 6)

### Team Parallelization

- Developer A: US1 aggregate + unit tests
- Developer B: US2 aggregate + unit tests
- Developer C: Integration fixtures/tests groundwork, then US3 handlers after aggregates land

---

## Notes

- Tasks remain strictly within Feature 2 scope and required files.
- No projection/MCP/Streamlit/LangGraph/compliance/audit ledger work is included.
- EventStore remains sole source of truth for all handler outcomes.
