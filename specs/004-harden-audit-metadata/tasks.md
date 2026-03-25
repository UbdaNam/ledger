# Tasks: Foundation Hardening & Audit Metadata

**Input**: Design documents from /specs/004-harden-audit-metadata/
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/hardening-audit-metadata-contract.md, quickstart.md

**Tests**: This feature explicitly requires unit + integration coverage, including real persistence-backed verification for metadata, model-version guards, and loser-side re-evaluation behavior.

**Organization**: Tasks are grouped by requested phase structure while mapping implementation work to user stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable (different files, no dependency on incomplete tasks)
- **[Story]**: User story label (`[US1]`, `[US2]`, `[US3]`) for user-story implementation phases
- Every task includes a concrete file path

## Phase 1: Review and Design Alignment

**Purpose**: Confirm what must change vs remain untouched before hardening implementation.

- [X] T001 Review current event metadata flow across src/models/events.py, src/event_store.py, and src/commands/handlers.py; record baseline gaps and untouched paths in specs/004-harden-audit-metadata/quickstart.md
- [X] T002 Review current AgentSession model-version handling and guard behavior in src/aggregates/agent_session.py and src/commands/handlers.py; record findings in specs/004-harden-audit-metadata/quickstart.md
- [X] T003 Review current aggregate lifecycle/state tracking in src/aggregates/loan_application.py and src/aggregates/agent_session.py; record refinement targets in specs/004-harden-audit-metadata/quickstart.md
- [X] T004 Identify exact change set vs untouched areas (schema, deferred-scope features, projection/read side) and record scope guardrail notes in specs/004-harden-audit-metadata/plan.md
- [X] T005 Validate baseline tests still pass before hardening start and record command/results in specs/004-harden-audit-metadata/quickstart.md

**Checkpoint**: Change boundaries are explicit and documented.

---

## Phase 2: Event Metadata Hardening (User Story 1 - P1)

**Goal**: Persist and load consistent `correlation_id` + `causation_id` metadata through real event-store paths.

**Independent Test**: Execute handler flows and verify persisted event metadata from real EventStore reads contains valid trace fields.

### Tests for User Story 1

- [X] T006 [P] [US1] Add unit tests for metadata normalization/validation in tests/unit/test_event_metadata_trace.py
- [X] T007 [P] [US1] Add integration test for submit-flow metadata persistence and loadability in tests/integration/test_event_metadata_persistence.py
- [X] T008 [P] [US1] Add integration test for dual-stream atomic metadata trace consistency in tests/integration/test_event_metadata_persistence.py

### Implementation for User Story 1

- [X] T009 [US1] Refine metadata model support for consistent trace keys in src/models/events.py
- [X] T010 [US1] Update metadata persistence consistency in real append paths (append + append_to_streams_atomic) in src/event_store.py
- [X] T011 [US1] Add handler-level metadata ingress and propagation through real append calls in src/commands/models.py and src/commands/handlers.py
- [X] T012 [US1] Update shared test fixtures for trace metadata helpers in tests/fixtures/domain_events.py
- [X] T013 [US1] Run metadata-focused tests with real PostgreSQL and record acceptance evidence in specs/004-harden-audit-metadata/quickstart.md

**Checkpoint**: Metadata traceability is persisted and verifiable from stored events.

---

## Phase 3: AgentSession Model-Version Guards (User Story 2 - P2)

**Goal**: Track model-version context explicitly and reject ambiguous completion flows.

**Independent Test**: Replay persisted session history and verify completion guards accept valid assumptions and reject invalid/missing/conflicting assumptions.

### Tests for User Story 2

- [X] T014 [P] [US2] Add unit tests for model-version context tracking and guard outcomes in tests/unit/test_agent_session_model_version.py
- [X] T015 [P] [US2] Add integration tests that use real persisted session history to verify model-version guard enforcement in tests/integration/test_agent_session_model_version_integration.py

### Implementation for User Story 2

- [X] T016 [US2] Refine AgentSession replay/apply state to track explicit context model-version in src/aggregates/agent_session.py
- [X] T017 [US2] Refine command models to carry model-version assumptions where required in src/commands/models.py
- [X] T018 [US2] Enforce model-version guard behavior for completion flow in src/commands/handlers.py
- [X] T019 [US2] Run model-version guard unit/integration suite and record acceptance evidence in specs/004-harden-audit-metadata/quickstart.md

**Checkpoint**: Model-version assumptions are explicit and guarded in real flows.

---

## Phase 4: Minimal Lifecycle/State Hardening (User Story 2 continuation)

**Goal**: Make LoanApplication and AgentSession lifecycle progression clearer without adding final-scope domain complexity.

**Independent Test**: Unit tests validate clearer state progression/phase semantics while preserving existing transition invariants.

### Tests for User Story 2 (Lifecycle)

- [X] T020 [P] [US2] Add/update LoanApplication lifecycle/state progression tests in tests/unit/test_loan_application.py
- [X] T021 [P] [US2] Add/update AgentSession lifecycle/state progression tests in tests/unit/test_agent_session.py

### Implementation for User Story 2 (Lifecycle)

- [X] T022 [US2] Refine LoanApplication lifecycle/state readability (explicit/derived progression semantics) in src/aggregates/loan_application.py
- [X] T023 [US2] Refine AgentSession lifecycle/state readability (explicit/derived progression semantics) in src/aggregates/agent_session.py
- [X] T024 [US2] Add acceptance check proving no expansion into final-scope domain complexity and record result in specs/004-harden-audit-metadata/plan.md

**Checkpoint**: Lifecycle/state logic is clearer, readable, and still scope-disciplined.

---

## Phase 5: Concurrency Loser Retry/Re-evaluate Behavior (User Story 3 - P3)

**Goal**: Prove loser-side handling is reload → replay → re-evaluate, not blind retry.

**Independent Test**: Under real contention, loser path behavior demonstrates re-evaluation against fresh persisted state before any follow-up decision.

### Tests for User Story 3

- [X] T025 [P] [US3] Add integration-style test for loser-side reload/replay/re-evaluate behavior using real EventStore persistence in tests/integration/test_concurrency_loser_reevaluation.py
- [X] T026 [P] [US3] Add negative-path test proving blind retry is not used for loser flow in tests/integration/test_concurrency_loser_reevaluation.py

### Implementation for User Story 3

- [X] T027 [US3] Refine handler/orchestration loser-path behavior documentation and minimal flow hooks for re-evaluation semantics in src/commands/handlers.py
- [X] T028 [US3] Document operational loser-side correctness path (reload → replay → re-evaluate) in specs/004-harden-audit-metadata/quickstart.md
- [X] T029 [US3] Run real persistence-backed concurrency loser verification and record command/results evidence in specs/004-harden-audit-metadata/quickstart.md

**Checkpoint**: Concurrency loser behavior is explicit, tested, and evidence-backed.

---

## Phase 6: Documentation and Consistency

**Purpose**: Keep docs accurate, verify scope discipline, and finalize constitution alignment.

- [X] T030 [P] Update DOMAIN_NOTES hardening sections for correlation/causation metadata, model-version guards, lifecycle clarity, and loser-side re-evaluation in DOMAIN_NOTES.md
- [X] T031 [P] Update README usage/setup only if command or behavior clarification is required by hardening changes in README.md
- [X] T032 Verify no accidental deferred-scope introduction (ComplianceRecord, AuditLedger, projections, MCP, Streamlit, LangGraph, upcasting, integrity) and record in specs/004-harden-audit-metadata/plan.md
- [X] T033 Run full suite + focused hardening verification commands and record real outputs in specs/004-harden-audit-metadata/quickstart.md
- [X] T034 Re-run constitution compliance check (event truth, no fake execution, domain rules in domain, scope discipline) and record final pass in specs/004-harden-audit-metadata/plan.md

**Checkpoint**: Hardening remains narrow, evidence-based, and constitution-compliant.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies
- **Phase 2 (US1)**: Depends on Phase 1
- **Phase 3 (US2 model-version)**: Depends on Phase 1 and can proceed after metadata contract baseline is clear
- **Phase 4 (US2 lifecycle)**: Depends on Phase 3
- **Phase 5 (US3)**: Depends on Phases 2–4
- **Phase 6**: Depends on all prior phases

### User Story Dependencies

- **US1 (P1)**: Foundation for traceability evidence
- **US2 (P2)**: Guard/lifecycle hardening can begin after review baseline and should complete before final concurrency behavior verification
- **US3 (P3)**: Depends on stable metadata + guard behavior to validate loser re-evaluation correctness

### Within Each User Story

- Add tests first
- Implement/refine domain and handler logic
- Run real verification
- Record evidence and acceptance results

---

## Parallel Execution Examples

### User Story 1 (US1)

- Run in parallel: T006, T007, T008
- Then run sequentially: T009 → T010 → T011 → T012 → T013

### User Story 2 (US2)

- Run in parallel: T014, T015
- Then run sequentially: T016 → T017 → T018 → T019
- Lifecycle refinement parallel tests: T020 and T021, then T022 → T023 → T024

### User Story 3 (US3)

- Run in parallel: T025 and T026
- Then run sequentially: T027 → T028 → T029

---

## Implementation Strategy

### MVP First (US1)

1. Complete Phase 1 review/design alignment.
2. Complete Phase 2 metadata hardening.
3. Validate metadata persistence from real stored events.

### Incremental Delivery

1. Deliver US1 metadata hardening and evidence.
2. Deliver US2 model-version + lifecycle hardening and evidence.
3. Deliver US3 loser-side re-evaluation correctness and evidence.
4. Finalize docs/consistency checks.

### Explicit Deferred Scope (Do Not Implement in this feature)

- ComplianceRecord
- AuditLedger
- projections/read-side expansion
- MCP
- Streamlit
- LangGraph
- upcasting pipeline implementation
- integrity subsystem

---

## Notes

- Tasks are intentionally narrow and backward-compatible with existing event history.
- Real persistence-backed tests are required where correctness claims involve stored metadata or concurrency behavior.
- No fabricated metadata, execution logs, or retry outcomes are allowed.
