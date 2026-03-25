# Tasks: Upcasting, Integrity & Gas Town Recovery

**Input**: Design documents from /specs/007-upcasting-integrity-recovery/
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/upcasting-integrity-recovery-contract.md

**Tests**: Unit and real PostgreSQL-backed integration tests are REQUIRED for this feature.

**Organization**: Tasks are grouped by requested phase sequence and mapped to user stories where applicable.

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Review and design alignment

**Purpose**: Confirm versioning/replay baseline and lock event scope before implementation.

- [ ] T001 Review event versioning assumptions in src/models/events.py and record findings in specs/007-upcasting-integrity-recovery/research.md.
- [ ] T002 Review EventStore load paths in src/event_store.py and record where upcasting hooks will be applied in specs/007-upcasting-integrity-recovery/plan.md.
- [ ] T003 Review AgentSession replay/history shape in src/aggregates/agent_session.py and src/models/domain_event_types.py for recovery suitability; capture gap notes in specs/007-upcasting-integrity-recovery/research.md.
- [ ] T004 [P] Identify event types requiring versioned upcasting now and document target version transitions in specs/007-upcasting-integrity-recovery/data-model.md.
- [ ] T005 [P] Refine upcasting/integrity/recovery contract details in specs/007-upcasting-integrity-recovery/contracts/upcasting-integrity-recovery-contract.md.
- [ ] T006 Record Phase 1 acceptance evidence (versioning baseline, AgentSession recovery suitability, upcasting scope list) in specs/007-upcasting-integrity-recovery/quickstart.md.

---

## Phase 2: Upcaster registry foundation

**Purpose**: Implement registry mechanics and automatic load-path application without mutating persisted rows.

- [ ] T007 [P] [US1] Add unit test skeleton for registry registration and chained apply behavior in tests/test_upcasting.py.
- [ ] T008 [US1] Implement UpcasterRegistry core interfaces and transition map in src/upcasting/registry.py.
- [ ] T009 [US1] Implement explicit register/register_many APIs and deterministic apply logic in src/upcasting/registry.py.
- [ ] T010 [US1] Add registry bootstrap/export wiring in src/upcasting/__init__.py.
- [ ] T011 [US1] Integrate registry application into EventStore load paths in src/event_store.py (load_stream/load_all) with no persistence rewrite.
- [ ] T012 [US1] Add explicit raw-load helper path in src/event_store.py for immutability/integration verification comparisons.
- [ ] T013 [P] [US1] Add unit tests for automatic load-path registry application and missing-transition error behavior in tests/test_upcasting.py.
- [ ] T014 [US1] Record Phase 2 acceptance evidence (auto-load upcasting and non-mutation guarantees) in specs/007-upcasting-integrity-recovery/quickstart.md.

**Checkpoint**: Registry foundation is in place and load paths apply upcasting automatically.

---

## Phase 3: Concrete upcasters

**Purpose**: Implement required upcasters and conservative inference policy for current versioned event types.

- [ ] T015 [P] [US1] Add failing unit tests for required version transitions in tests/test_upcasting.py.
- [ ] T016 [US1] Implement concrete upcaster functions and transition table in src/upcasting/upcasters.py.
- [ ] T017 [US1] Implement upcasters for agent.session_context_loaded v1->v2 and agent.credit_analysis_completed v1->v2 in src/upcasting/upcasters.py.
- [ ] T018 [US1] Implement upcaster for loan.credit_analysis_completed v1->v2 in src/upcasting/upcasters.py.
- [ ] T019 [US1] Encode conservative inference rules (deterministic-only inference, null fallback, inference_notes) in src/upcasting/upcasters.py.
- [ ] T020 [P] [US1] Add field-level inference/null behavior tests in tests/test_upcasting.py.
- [ ] T021 [P] [US1] Add deterministic repeatability tests for transition outputs in tests/test_upcasting.py.
- [ ] T022 [US1] Document final inference rules and null policy in specs/007-upcasting-integrity-recovery/contracts/upcasting-integrity-recovery-contract.md.
- [ ] T023 [US1] Record Phase 3 acceptance evidence (supported transitions + conservative inference behavior) in specs/007-upcasting-integrity-recovery/quickstart.md.

**Checkpoint**: Required concrete upcasters and inference rules are defined and test-covered.

---

## Phase 4: Upcasting immutability verification

**Purpose**: Prove raw persisted events stay immutable while load-time upcasting returns newer shapes.

- [ ] T024 [P] [US1] Add integration fixture helpers for inserting legacy-version events and querying raw persisted payloads in tests/fixtures/upcasting.py.
- [ ] T025 [US1] Implement tests/test_upcasting.py with unit + persistence-backed immutability verification scenarios.
- [ ] T026 [US1] Add real DB integration test for v1 persisted event -> upcasted load shape in tests/integration/test_upcasting_integration.py.
- [ ] T027 [US1] Add explicit assertion that raw DB payload and stored event_version remain unchanged in tests/integration/test_upcasting_integration.py.
- [ ] T028 [US1] Add explicit assertion that upcasting outputs are derived from persisted rows only (no fabricated in-memory substitute paths) in tests/integration/test_upcasting_integration.py.
- [ ] T029 [US1] Record Phase 4 acceptance evidence (raw immutability + upcasted load shape) in specs/007-upcasting-integrity-recovery/quickstart.md.

**Checkpoint**: Historical compatibility is proven without rewriting immutable storage.

---

## Phase 5: Integrity chain

**Purpose**: Implement and validate tamper-evident SHA-256 audit chain over persisted history.

- [ ] T030 [P] [US2] Add unit test skeleton for chain-link construction/verification in tests/unit/test_integrity_chain.py.
- [ ] T031 [US2] Implement canonical hash input builder and chain-link construction in src/integrity/audit_chain.py.
- [ ] T032 [US2] Implement verify flow with explicit first-failure detection output in src/integrity/audit_chain.py.
- [ ] T033 [US2] Implement tamper mismatch detection semantics and verification result models in src/integrity/audit_chain.py.
- [ ] T034 [P] [US2] Add unit tests for normal pass verification and deterministic hash stability in tests/unit/test_integrity_chain.py.
- [ ] T035 [P] [US2] Add unit tests for mismatch detection and first failing global position reporting in tests/unit/test_integrity_chain.py.
- [ ] T036 [US2] Add persistence-backed integration test for baseline integrity pass in tests/integration/test_integrity_chain_integration.py.
- [ ] T037 [US2] Add persistence-backed integration tamper test (controlled row mutation in test DB) in tests/integration/test_integrity_chain_integration.py.
- [ ] T038 [US2] Record Phase 5 acceptance evidence (pass/fail verification and tamper detection) in specs/007-upcasting-integrity-recovery/quickstart.md.

**Checkpoint**: Integrity chain behavior is explicit, deterministic, and tamper-detecting.

---

## Phase 6: Gas Town recovery

**Purpose**: Implement reconstruction API and core safety classification behavior.

- [ ] T039 [P] [US3] Add unit test skeleton for reconstruction result structure and status classification in tests/test_gas_town.py.
- [ ] T040 [US3] Implement recovery models and reconstruct_agent_context() contract in src/integrity/gas_town.py.
- [ ] T041 [US3] Implement persisted AgentSession load + replay analysis in src/integrity/gas_town.py.
- [ ] T042 [US3] Implement summarized historical-context generation for older events in src/integrity/gas_town.py.
- [ ] T043 [US3] Implement preservation of most recent critical events verbatim in src/integrity/gas_town.py.
- [ ] T044 [US3] Implement pending-work derivation and session health status output in src/integrity/gas_town.py.
- [ ] T045 [US3] Implement explicit NEEDS_RECONCILIATION classification for partial/incomplete state in src/integrity/gas_town.py.
- [ ] T046 [US3] Implement tests/test_gas_town.py using simulated crash histories persisted via real EventStore paths.
- [ ] T047 [US3] Add integration test for complete-session recovery classification in tests/integration/test_gas_town_integration.py.
- [ ] T048 [US3] Add integration test for incomplete-session NEEDS_RECONCILIATION classification in tests/integration/test_gas_town_integration.py.
- [ ] T049 [US3] Record Phase 6 acceptance evidence (context structure, summarization, verbatim critical events, reconciliation flags) in specs/007-upcasting-integrity-recovery/quickstart.md.

**Checkpoint**: Gas Town reconstruction is implemented and classifies continuation safety correctly.

---

## Phase 7: Recovery sufficiency and safety verification

**Purpose**: Prove reconstructed context is sufficient for safe continuation and blocks unsafe continuation paths.

- [ ] T050 [P] [US3] Add integration-style verification that reconstructed context contains sufficient continuation cues for complete sessions in tests/integration/test_gas_town_integration.py.
- [ ] T051 [P] [US3] Add integration-style verification that partial decision workflows trigger reconciliation (not safe continuation) in tests/integration/test_gas_town_integration.py.
- [ ] T052 [US3] Add end-to-end scenario test covering upcasting + recovery interplay on legacy session history in tests/integration/test_gas_town_integration.py.
- [ ] T053 [US3] Add explicit assertion that recovery uses persisted event store only (no projection/in-memory dependency) in tests/integration/test_gas_town_integration.py.
- [ ] T054 [US3] Record Phase 7 acceptance evidence (safe continuation sufficiency + unsafe-state rejection) in specs/007-upcasting-integrity-recovery/quickstart.md.

**Checkpoint**: Recovery output is operationally sufficient and safety-enforced.

---

## Phase 8: Documentation and consistency

**Purpose**: Finalize docs, scope discipline, and deferred-boundary confirmation.

- [ ] T055 Update architecture notes for upcasting/integrity/recovery in DOMAIN_NOTES.md.
- [ ] T056 Create or update DESIGN.md with upcasting inference and integrity tradeoff notes only if architecture-level design detail is required.
- [ ] T057 Update README.md only if setup/run behavior changed for this feature.
- [ ] T058 [P] Record explicit deferred-scope section (MCP/Streamlit/LangGraph UI/bonus what-if/regulatory packaging) in specs/007-upcasting-integrity-recovery/quickstart.md.
- [ ] T059 [P] Verify no accidental deferred-scope implementation in src/ and tests/ and record result in specs/007-upcasting-integrity-recovery/plan.md.
- [ ] T060 [P] Run focused unit and integration test selections and record command evidence/results in specs/007-upcasting-integrity-recovery/quickstart.md.
- [ ] T061 Re-check constitution alignment and record final pass evidence in specs/007-upcasting-integrity-recovery/plan.md.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies.
- **Phase 2**: Depends on Phase 1.
- **Phase 3**: Depends on Phase 2.
- **Phase 4**: Depends on Phase 3.
- **Phase 5**: Depends on Phase 2 (registry/load-path baseline available).
- **Phase 6**: Depends on Phase 2 and Phase 3 (recovery consumes upcast-capable loads).
- **Phase 7**: Depends on Phase 6.
- **Phase 8**: Depends on all prior phases.

### User Story Dependencies

- **US1 (Upcasting compatibility)**: Phases 2–4.
- **US2 (Integrity verification)**: Phase 5 (can proceed after foundational upcasting integration points are available).
- **US3 (Gas Town recovery)**: Phases 6–7 (depends on upcast-capable load path).

### Dependency Graph

- US1 -> US3
- US2 independent after foundation

---

## Parallel Execution Examples

### US1 parallel opportunities

- Run together: T015, T020, T021 once initial transitions are defined.
- Run together: T024 and T025 to prepare immutability test scaffolding + core tests.

### US2 parallel opportunities

- Run together: T034 and T035 after T031–T033 land.
- Run together: T036 and T037 after unit behavior is stable.

### US3 parallel opportunities

- Run together: T047 and T048 after T040–T046 core recovery behavior exists.
- Run together: T050 and T051 during final recovery sufficiency validation.

---

## Implementation Strategy

### MVP First (US1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 and Phase 4.
3. Validate upcasting + immutability with real persisted events.

### Incremental Delivery

1. Deliver US1 (historical replay compatibility + immutability).
2. Deliver US2 (tamper-evident integrity verification).
3. Deliver US3 (crash recovery with reconciliation safety).
4. Finalize with Phase 8 documentation and scope guard checks.

### Deferred to Later Features

- MCP interfaces/endpoints for upcasting or recovery exposure.
- Streamlit/dashboard presentation wiring.
- LangGraph UI orchestration integration.
- Bonus what-if analysis workflows.
- Regulatory packaging/export workflows.

