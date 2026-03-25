# Tasks: CQRS Read Models & Projection Daemon

**Input**: Design documents from /specs/006-cqrs-read-models-daemon/
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/projection-daemon-contract.md

**Tests**: Unit and real PostgreSQL-backed integration tests are REQUIRED for this feature.

**Organization**: Tasks are grouped by execution phase and mapped to user stories with labels where applicable.

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Review and design alignment

**Purpose**: Confirm existing event-store/read-side baseline and lock event-to-projection boundaries before schema/code changes.

- [ ] T001 Review global ordering and batch-read behavior in src/event_store.py; document ordered-read guarantees and limits in specs/006-cqrs-read-models-daemon/research.md.
- [ ] T002 Review event metadata normalization (`correlation_id`, `causation_id`, event identifiers) in src/event_store.py and src/models/events.py; document projection metadata assumptions in specs/006-cqrs-read-models-daemon/research.md.
- [ ] T003 Review current checkpoint persistence behavior and usage points for projection_checkpoints across src/schema.sql and src/event_store.py; document current behavior and gaps in specs/006-cqrs-read-models-daemon/research.md.
- [ ] T004 [P] Build event inventory for Features 1-4 by reviewing src/models/domain_event_types.py and map which events feed each projection in specs/006-cqrs-read-models-daemon/data-model.md.
- [ ] T005 [P] Refine projection contracts for ApplicationSummary, AgentPerformance, and ComplianceAudit event inputs/outputs in specs/006-cqrs-read-models-daemon/contracts/projection-daemon-contract.md.
- [ ] T006 Identify required projection tables and schema deltas by reviewing src/schema.sql against plan.md/data-model.md; record concrete DDL change plan in specs/006-cqrs-read-models-daemon/plan.md.
- [ ] T007 Record Phase 1 acceptance checklist (ordering confirmed, metadata confirmed, event maps confirmed, schema delta confirmed) in specs/006-cqrs-read-models-daemon/quickstart.md.

---

## Phase 2: Projection schema and checkpoint foundation

**Purpose**: Add read-model table foundation and verify checkpoint behavior assumptions before projection logic implementation.

- [ ] T008 Add DDL for application_summary_projection in src/schema.sql with keys, trace metadata fields, last_event_global_position, and updated_at.
- [ ] T009 Add DDL for agent_performance_projection in src/schema.sql with aggregation fields, trace metadata fields, last_event_global_position, and updated_at.
- [ ] T010 Add DDL for compliance_audit_projection in src/schema.sql with governance fields, trace metadata fields, last_event_global_position, and updated_at.
- [ ] T011 Update projection_checkpoints DDL/indexes in src/schema.sql only as needed to guarantee per-projection monotonic progress tracking.
- [ ] T012 [P] Add schema verification integration test for projection table writes in tests/integration/test_projection_schema_assumptions.py.
- [ ] T013 [P] Add schema verification integration test for projection_checkpoints update semantics in tests/integration/test_projection_checkpoint_schema_assumptions.py.
- [ ] T014 Create shared projection test fixtures (DB cleanup, checkpoint setup, seed event persistence helpers) in tests/fixtures/projections.py.
- [ ] T015 Record Phase 2 acceptance evidence (DDL applied, write assumptions verified, checkpoint assumptions verified) in specs/006-cqrs-read-models-daemon/quickstart.md.

**Checkpoint**: Projection schema and checkpoint foundation are ready.

---

## Phase 3: ApplicationSummary projection (Priority: P1) 🎯 MVP slice

**Goal**: Provide current application read state derived from persisted events.

**Independent Test**: Persist application/compliance events, run ApplicationSummary projection, and verify row state equals expected replay outcome.

### Tests for ApplicationSummary

- [ ] T016 [P] [US1] Add unit tests for ApplicationSummary event-to-state transitions in tests/unit/test_application_summary_projection.py.
- [ ] T017 [P] [US1] Add unit tests for unknown-event ignore behavior and idempotent re-apply behavior in tests/unit/test_application_summary_projection.py.
- [ ] T018 [P] [US1] Add integration test that persists real events then projects into application_summary_projection in tests/integration/test_application_summary_projection_integration.py.

### Implementation for ApplicationSummary

- [ ] T019 [US1] Create src/projections/**init**.py to expose projection modules and shared interfaces.
- [ ] T020 [US1] Implement event-to-state mapping and upsert logic for ApplicationSummary in src/projections/application_summary.py.
- [ ] T021 [US1] Implement SQL read/write helpers for application_summary_projection in src/projections/application_summary.py.
- [ ] T022 [US1] Integrate typed payload parsing and metadata extraction in src/projections/application_summary.py using src/models/events.py.
- [ ] T023 [US1] Add acceptance integration assertion coverage for required fields (state flags, decision/compliance fields, trace metadata, position) in tests/integration/test_application_summary_projection_integration.py.
- [ ] T024 [US1] Record ApplicationSummary acceptance results in specs/006-cqrs-read-models-daemon/quickstart.md.

**Checkpoint**: ApplicationSummary projection is functional and independently testable.

---

## Phase 4: AgentPerformance projection (Priority: P1 continuation)

**Goal**: Provide session-level agent execution and metric aggregation read state from persisted events.

**Independent Test**: Persist session/agent events, run AgentPerformance projection, and verify deterministic metric aggregation.

### Tests for AgentPerformance

- [ ] T025 [P] [US1] Add unit tests for AgentPerformance metric aggregation and latest-attribute updates in tests/unit/test_agent_performance_projection.py.
- [ ] T026 [P] [US1] Add unit tests for idempotent re-apply and unknown-event safety in tests/unit/test_agent_performance_projection.py.
- [ ] T027 [P] [US1] Add integration test that persists real agent/session events and projects into agent_performance_projection in tests/integration/test_agent_performance_projection_integration.py.

### Implementation for AgentPerformance

- [ ] T028 [US1] Implement event-to-metrics mapping and upsert logic for AgentPerformance in src/projections/agent_performance.py.
- [ ] T029 [US1] Implement SQL read/write helpers for agent_performance_projection in src/projections/agent_performance.py.
- [ ] T030 [US1] Implement completion counter and latest decision/model attribution handling in src/projections/agent_performance.py.
- [ ] T031 [US1] Add acceptance integration assertions for metric fields, trace metadata, and position tracking in tests/integration/test_agent_performance_projection_integration.py.
- [ ] T032 [US1] Record AgentPerformance acceptance results in specs/006-cqrs-read-models-daemon/quickstart.md.

**Checkpoint**: AgentPerformance projection is functional and independently testable.

---

## Phase 5: ComplianceAudit projection (Priority: P1 completion)

**Goal**: Provide compliance/audit-focused read outputs suitable for governance review.

**Independent Test**: Persist compliance/audit events, run ComplianceAudit projection, and verify readiness/audit-linkage fields.

### Tests for ComplianceAudit

- [ ] T033 [P] [US1] Add unit tests for ComplianceAudit state transitions and audit-link updates in tests/unit/test_compliance_audit_projection.py.
- [ ] T034 [P] [US1] Add unit tests for unknown-event safety and idempotent update behavior in tests/unit/test_compliance_audit_projection.py.
- [ ] T035 [P] [US1] Add integration test with real persisted compliance/audit events into compliance_audit_projection in tests/integration/test_compliance_audit_projection_integration.py.

### Implementation for ComplianceAudit

- [ ] T036 [US1] Implement compliance-oriented mapping and upsert logic in src/projections/compliance_audit.py.
- [ ] T037 [US1] Implement SQL read/write helpers for compliance_audit_projection in src/projections/compliance_audit.py.
- [ ] T038 [US1] Implement audit-friendly output field updates (entry count, latest linked stream/event reference, readiness reason) in src/projections/compliance_audit.py.
- [ ] T039 [US1] Add acceptance integration assertions for governance fields, trace metadata, and position tracking in tests/integration/test_compliance_audit_projection_integration.py.
- [ ] T040 [US1] Record ComplianceAudit acceptance results in specs/006-cqrs-read-models-daemon/quickstart.md.

**Checkpoint**: All P1 projection tables are functional and reproducible from persisted events.

---

## Phase 6: Projection daemon (Priority: P2)

**Goal**: Process events in global order with checkpoint-safe progress and restart/resume behavior.

**Independent Test**: Run daemon across multiple batches, restart from checkpoint, and verify monotonic progression with no skipped/duplicated ranges.

### Tests for Projection Daemon

- [ ] T041 [P] [US2] Add unit tests for daemon ordering, per-projection checkpoint update rules, and unknown-event handling in tests/unit/test_projection_daemon.py.
- [ ] T042 [P] [US2] Add integration test for checkpoint progression across batches in tests/integration/test_projection_daemon_checkpoint_progression.py.
- [ ] T043 [P] [US2] Add integration test for restart/resume behavior from stored checkpoint in tests/integration/test_projection_daemon_restart_resume.py.
- [ ] T044 [P] [US2] Add integration test for daemon rebuild mode equivalence with incremental mode in tests/integration/test_projection_daemon_rebuild_equivalence.py.

### Implementation for Projection Daemon

- [ ] T045 [US2] Implement daemon orchestration and projection registration in src/projections/daemon.py.
- [ ] T046 [US2] Implement global-order batch consumption using EventStore load_all in src/projections/daemon.py.
- [ ] T047 [US2] Implement checkpoint load/initialize/update flow for each projection in src/projections/daemon.py.
- [ ] T048 [US2] Implement restart-safe resume semantics (checkpoint + 1 behavior) in src/projections/daemon.py.
- [ ] T049 [US2] Implement minimal explicit lag exposure helper in src/projections/daemon.py and validate in tests/unit/test_projection_daemon.py.
- [ ] T050 [US2] Add end-to-end integration scenario that validates all three projections update during daemon run in tests/integration/test_projection_daemon_full_flow.py.
- [ ] T051 [US2] Record daemon acceptance evidence (ordering, checkpoints, resume, lag) in specs/006-cqrs-read-models-daemon/quickstart.md.

**Checkpoint**: Ordered daemon with durable checkpoint behavior is operationally safe.

---

## Phase 7: Rebuild and stale-read verification (Priority: P3)

**Goal**: Verify deterministic rebuilds and document/read-test eventual consistency boundaries.

**Independent Test**: Regenerate projections from persisted history and confirm consistent terminal state while write-side correctness remains unaffected by read lag.

### Tests for Rebuild and Stale-Read Verification

- [ ] T052 [P] [US3] Add integration test for full projection rebuild from persisted history in tests/integration/test_projection_rebuild_from_history.py.
- [ ] T053 [P] [US3] Add integration test verifying consistency between incremental state and rebuilt state across all projection tables in tests/integration/test_projection_rebuild_consistency.py.
- [ ] T054 [P] [US3] Add integration test proving write-side command correctness is independent of projection freshness/lag in tests/integration/test_write_side_independent_of_projection_lag.py.
- [ ] T055 [P] [US3] Add unit test coverage for lag calculation edge cases in tests/unit/test_projection_lag_calculation.py.

### Implementation and Documentation for Rebuild/Stale-Read

- [ ] T056 [US3] Implement explicit rebuild entrypoint (projection table reset + replay) in src/projections/daemon.py.
- [ ] T057 [US3] Document stale-read expectations and CQRS boundaries in specs/006-cqrs-read-models-daemon/quickstart.md and specs/006-cqrs-read-models-daemon/contracts/projection-daemon-contract.md.
- [ ] T058 [US3] Record P3 acceptance evidence (rebuild determinism and stale-read behavior) in specs/006-cqrs-read-models-daemon/quickstart.md.

**Checkpoint**: Rebuild determinism and lag semantics are verified and documented.

---

## Phase 8: Documentation and consistency

**Purpose**: Finalize docs, enforce scope discipline, and capture deferred work explicitly.

- [ ] T059 Update architecture explanation in DOMAIN_NOTES.md only for actual projection/daemon design changes introduced by this feature.
- [ ] T060 Update README.md only if setup, commands, or run behavior changed due to projection daemon/rebuild workflow.
- [ ] T061 Add explicit deferred-scope section (MCP/Streamlit/LangGraph/upcasting/integrity) in specs/006-cqrs-read-models-daemon/quickstart.md.
- [ ] T062 [P] Verify no accidental MCP, Streamlit, LangGraph, upcasting, or integrity implementation appears in src/ and tests/; record verification notes in specs/006-cqrs-read-models-daemon/plan.md.
- [ ] T063 [P] Run full relevant test selection and record pass results in specs/006-cqrs-read-models-daemon/quickstart.md.
- [ ] T064 Re-check constitution alignment and record final pass in specs/006-cqrs-read-models-daemon/plan.md.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies.
- **Phase 2**: Depends on Phase 1.
- **Phases 3–5 (US1)**: Depend on Phase 2; can execute in sequence per projection module.
- **Phase 6 (US2)**: Depends on completion of US1 projection modules in Phases 3–5.
- **Phase 7 (US3)**: Depends on Phase 6 daemon implementation.
- **Phase 8**: Depends on all prior phases.

### User Story Dependencies

- **US1 (Read Models Built from Event History)**: Starts after Phase 2.
- **US2 (Ordered Projection Daemon with Checkpointing)**: Starts after US1 is in place.
- **US3 (Lag and Operational Readiness)**: Starts after US2 is in place.

### Dependency Graph

- US1 → US2 → US3

---

## Parallel Execution Examples

### US1 parallel opportunities

- Run together: T016, T017, T018 (ApplicationSummary tests).
- Run together: T025, T026, T027 (AgentPerformance tests).
- Run together: T033, T034, T035 (ComplianceAudit tests).

### US2 parallel opportunities

- Run together: T041, T042, T043, T044 (daemon unit/integration coverage tasks).

### US3 parallel opportunities

- Run together: T052, T053, T054, T055 (rebuild/lag correctness tests).

---

## Implementation Strategy

### MVP First (US1)

1. Complete Phase 1 and Phase 2.
2. Deliver Phases 3–5 (all three read models and tests).
3. Validate US1 independently with real persisted events.

### Incremental Delivery

1. US1: Projection tables + projection logic + integration evidence.
2. US2: Daemon ordering + checkpoint progression + restart safety.
3. US3: Rebuild determinism + lag/stale-read verification.
4. Finalize with Phase 8 documentation and scope guard checks.

### Deferred to Later Features

- MCP resources/endpoints for projection exposure.
- Streamlit/dashboard presentation layers.
- LangGraph orchestration changes.
- Event upcasting framework.
- Integrity subsystem work.
