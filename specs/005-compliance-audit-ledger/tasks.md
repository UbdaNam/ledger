# Tasks: Compliance Record & Audit Ledger

**Input**: Design documents from `/specs/005-compliance-audit-ledger/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/compliance-audit-ledger-contract.md, quickstart.md

**Tests**: This feature explicitly requires unit + integration tests with real persistence-backed verification (no mocked replay/traceability proof).

**Organization**: Tasks are grouped by phase and mapped to user stories for independent implementation and validation.

## Phase 1: Review and design alignment

**Purpose**: Confirm existing metadata + orchestration behavior and lock design decisions before coding.

- [ ] T001 Review event metadata normalization flow in src/models/events.py, src/event_store.py, and src/commands/handlers.py; AC: written summary added to specs/005-compliance-audit-ledger/research.md.
- [ ] T002 Review aggregate-handler interaction boundaries in src/aggregates/loan_application.py, src/aggregates/agent_session.py, and src/commands/handlers.py; AC: connection notes for compliance/audit flow added to specs/005-compliance-audit-ledger/plan.md.
- [ ] T003 Identify required supporting event definitions/helpers in src/models/domain_event_types.py, src/commands/models.py, and tests/fixtures/domain_events.py; AC: required additions captured in specs/005-compliance-audit-ledger/research.md.
- [ ] T004 Align contracts and scope notes in specs/005-compliance-audit-ledger/contracts/compliance-audit-ledger-contract.md; AC: deferred items (projections/MCP/Streamlit/LangGraph/upcasting/integrity) explicitly listed as out-of-scope.

---

## Phase 2: Compliance event model and aggregate (User Story 1, Priority: P1) 🎯 MVP

**Goal**: Deliver replayable `ComplianceRecord` lifecycle and readiness governance.

**Independent Test**: Replay persisted compliance events and verify deterministic state + transition guards.

- [ ] T005 [US1] Add failing unit tests for compliance replay and valid lifecycle transitions in tests/unit/test_compliance_record.py; AC: tests fail against current code before implementation.
- [ ] T006 [US1] Add failing unit tests for invalid transitions/readiness incompleteness in tests/unit/test_compliance_record.py; AC: tests assert explicit domain error paths.
- [ ] T007 [US1] Define compliance event constants in src/models/domain_event_types.py; AC: constants cover initialize/check/readiness events and are referenced by tests.
- [ ] T008 [US1] Extend event schemas/validation for compliance payloads in src/models/events.py; AC: payload fields and metadata expectations match contract.
- [ ] T009 [US1] Implement `ComplianceRecord` aggregate replay/apply structure in src/aggregates/compliance_record.py; AC: aggregate state derives only from event history.
- [ ] T010 [US1] Implement explicit compliance lifecycle and readiness completeness guards in src/aggregates/compliance_record.py; AC: invalid progression is rejected deterministically.
- [ ] T011 [US1] Wire aggregate exports and test fixtures in src/aggregates/**init**.py and tests/fixtures/domain_events.py; AC: tests can build compliance histories without inline duplication.
- [ ] T012 [US1] Make compliance unit tests pass in tests/unit/test_compliance_record.py; AC: replay determinism and guard behavior are fully green.

---

## Phase 3: Audit event model and aggregate (User Story 2, Priority: P2)

**Goal**: Deliver replayable `AuditLedger` with causal trace-link enforcement.

**Independent Test**: Replay audit events and verify link-chain correctness with orphan rejection.

- [ ] T013 [US2] Add failing unit tests for audit replay and link-chain construction in tests/unit/test_audit_ledger.py; AC: tests fail first and assert deterministic reconstruction.
- [ ] T014 [US2] Add failing unit tests for invalid/orphaned audit scenarios in tests/unit/test_audit_ledger.py; AC: orphaned entries and broken links are rejected.
- [ ] T015 [US2] Define audit event constants in src/models/domain_event_types.py; AC: constants cover ledger initialize/entry/link-chain events.
- [ ] T016 [US2] Extend event schemas/validation for audit payloads in src/models/events.py; AC: audit payloads include fields required by contract.
- [ ] T017 [US2] Implement `AuditLedger` aggregate replay/apply structure in src/aggregates/audit_ledger.py; AC: aggregate state is fully replay-derived.
- [ ] T018 [US2] Enforce correlation/causation linkage invariants in src/aggregates/audit_ledger.py; AC: context-free entries are rejected.
- [ ] T019 [US2] Wire aggregate exports and audit fixtures in src/aggregates/**init**.py and tests/fixtures/domain_events.py; AC: reusable fixture builders exist for audit histories.
- [ ] T020 [US2] Make audit unit tests pass in tests/unit/test_audit_ledger.py; AC: replay/link tests and invalid-case tests are green.

---

## Phase 4: Handler integration (User Story 3, Priority: P3)

**Goal**: Integrate compliance/audit command flows through real EventStore append paths with metadata preservation.

**Independent Test**: Execute handler flows against PostgreSQL-backed EventStore and verify persisted event correctness.

- [ ] T021 [P] [US3] Add command models for compliance/audit operations in src/commands/models.py; AC: models cover initialize/check/readiness and audit entry/link commands.
- [ ] T022 [P] [US3] Add narrow shared helper module for metadata/link validation in src/commands/compliance_audit_support.py; AC: helper centralizes trace checks without changing domain ownership.
- [ ] T023 [US3] Extend compliance handler flows in src/commands/handlers.py to load/replay/decide/append via EventStore; AC: no bypass of real append path.
- [ ] T024 [US3] Extend audit handler flows in src/commands/handlers.py using shared helper where needed; AC: audit writes preserve causal metadata.
- [ ] T025 [US3] Enforce business rules in handler-to-aggregate orchestration in src/commands/handlers.py; AC: invalid compliance progression and invalid audit linkage are blocked pre-append.
- [ ] T026 [P] [US3] Add PostgreSQL integration tests for compliance command persistence in tests/integration/test_compliance_handlers_integration.py; AC: asserts persisted events and expected versions.
- [ ] T027 [P] [US3] Add PostgreSQL integration tests for audit command persistence in tests/integration/test_audit_handlers_integration.py; AC: asserts persisted entries and link events.
- [ ] T028 [US3] Add cross-stream metadata propagation integration test in tests/integration/test_compliance_audit_metadata_integration.py; AC: verifies correlation_id/causation_id continuity across related streams.
- [ ] T029 [US3] Extend DB test fixtures for compliance/audit stream setup in tests/fixtures/postgres.py and tests/fixtures/domain_events.py; AC: integration tests use shared real-persistence fixtures.

---

## Phase 5: Replay and traceability verification (User Story 3 continuation)

**Goal**: Prove replay correctness and coherent cross-stream traceability from persisted events.

**Independent Test**: Load persisted histories from real EventStore and verify replayed aggregate states and trace chains.

- [ ] T030 [P] [US3] Add integration replay verification for `ComplianceRecord` in tests/integration/test_compliance_replay_integration.py; AC: replayed compliance lifecycle/readiness matches persisted history.
- [ ] T031 [P] [US3] Add integration replay verification for `AuditLedger` in tests/integration/test_audit_replay_integration.py; AC: replayed audit chain matches persisted entries/events.
- [ ] T032 [US3] Add integration trace-coherence test across streams in tests/integration/test_trace_chain_coherence_integration.py; AC: related events are traceable via correlation_id and causation_id.
- [ ] T033 [US3] Enforce non-mocked persistence proof in tests/integration/test_compliance_replay_integration.py, tests/integration/test_audit_replay_integration.py, and tests/integration/test_trace_chain_coherence_integration.py; AC: all replay/trace tests use real EventStore fixtures and PostgreSQL-backed execution.
- [ ] T034 [US3] Record replay/trace verification evidence in specs/005-compliance-audit-ledger/quickstart.md; AC: includes test names, expected outputs, and persistence-backed proof notes.

---

## Phase 6: Documentation and consistency

**Purpose**: Finalize governance documentation and enforce strict scope boundaries.

- [ ] T035 Update domain architecture notes in DOMAIN_NOTES.md; AC: roles of `ComplianceRecord` and `AuditLedger` are documented with write-side governance boundaries.
- [ ] T036 Update README.md only if setup/usage changed; otherwise document explicit no-change rationale in specs/005-compliance-audit-ledger/quickstart.md; AC: README remains accurate and non-speculative.
- [ ] T037 Verify forbidden-scope components were not introduced by checking src/ and tests/ and record result in specs/005-compliance-audit-ledger/research.md; AC: no projections/MCP/Streamlit/LangGraph/upcasting/integrity artifacts added.
- [ ] T038 Run targeted unit + integration suites and capture real persistence-backed summary in specs/005-compliance-audit-ledger/quickstart.md; AC: pass/fail results and key assertions are documented.
- [ ] T039 Re-check constitution and deferred-scope statements in specs/005-compliance-audit-ledger/plan.md and specs/005-compliance-audit-ledger/spec.md; AC: no fake compliance outcomes or fake audit trails are claimed.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies.
- **Phase 2**: Depends on Phase 1 findings.
- **Phase 3**: Depends on Phase 1 findings; may run in parallel with late Phase 2 tasks only if event schema changes are non-conflicting.
- **Phase 4**: Depends on Phases 2 and 3 completion.
- **Phase 5**: Depends on Phase 4 completion and real persistence flows being implemented.
- **Phase 6**: Depends on Phases 2–5 completion.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 1.
- **US2 (P2)**: Starts after Phase 1; should stay independently testable.
- **US3 (P3)**: Starts after US1 and US2 domain primitives are available.

### Within-Story Ordering Rules

- Tests are written first and must fail before implementation.
- Event definitions precede aggregate/handler logic.
- Aggregate invariants precede integration wiring.
- Integration verification precedes documentation evidence finalization.

---

## Parallel Execution Examples

### User Story 1 (Compliance)

- Run in parallel:
  - T007 and T008 (event constants + schemas).

### User Story 2 (Audit)

- Run in parallel:
  - T015 and T016 (event constants + schemas).

### User Story 3 (Handler + Replay)

- Run in parallel:
  - T026 and T027 (separate integration files).
  - T030 and T031 (separate replay verification files).

---

## Implementation Strategy

### MVP First

1. Complete Phase 1.
2. Complete Phase 2 (US1).
3. Validate US1 independently (deterministic replay + readiness guards).

### Incremental Delivery

1. Add US2 (Phase 3) and validate independently.
2. Add US3 handler flows (Phase 4).
3. Add replay/traceability verification (Phase 5).
4. Finalize docs/scope checks (Phase 6).

### Deferred to Later Features (Do Not Implement Here)

- Projections/read-model infrastructure
- MCP endpoints/integration
- Streamlit/dashboard layers
- LangGraph/orchestration expansion
- Event upcasting framework
- Projection integrity subsystem

---

## Format Validation

All tasks use required checklist format: `- [ ] T### [P?] [US?] Description with file path`.
