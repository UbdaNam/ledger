# Tasks: Streamlit Playground Dashboard

**Input**: Design documents from /specs/009-streamlit-playground-dashboard/
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/dashboard-interface-contract.md, quickstart.md

**Tests**: Lightweight automated verification and manual end-to-end walkthrough validation are REQUIRED for this feature.

**Organization**: Tasks are grouped by requested phase sequence and mapped to user stories where applicable.

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Review and UI architecture alignment

**Purpose**: Confirm backend truth paths and finalize dashboard panel/navigation structure before coding.

- [ ] T001 Review MCP tool capabilities and error envelopes in src/mcp/tools.py and record dashboard action mapping notes in specs/009-streamlit-playground-dashboard/research.md.
- [ ] T002 Review MCP resource coverage and loading policy in src/mcp/resources.py and record panel-to-resource mapping in specs/009-streamlit-playground-dashboard/research.md.
- [ ] T003 Review projection models and checkpoint/lag behavior in src/projections/application_summary.py, src/projections/compliance_audit.py, src/projections/agent_performance.py, and src/projections/daemon.py; capture read-path constraints in specs/009-streamlit-playground-dashboard/plan.md.
- [ ] T004 [P] Review event feed access patterns in src/event_store.py (`load_all_raw`, `max_global_position`) and document feed polling strategy in specs/009-streamlit-playground-dashboard/plan.md.
- [ ] T005 [P] Review recovery/integrity outputs in src/integrity/gas_town.py and MCP `run_integrity_check` behavior in src/mcp/tools.py; record supported dashboard surfaces in specs/009-streamlit-playground-dashboard/research.md.
- [ ] T006 Define dashboard backend invocation matrix (control action -> MCP tool/resource/event-store read path) in specs/009-streamlit-playground-dashboard/contracts/dashboard-interface-contract.md.
- [ ] T007 Define dashboard panel structure and minimal page layout/navigation plan in specs/009-streamlit-playground-dashboard/plan.md.
- [ ] T008 Define presentation-only guardrails and non-authoritative state rules for Streamlit session usage in specs/009-streamlit-playground-dashboard/plan.md.
- [ ] T009 Add phase acceptance checklist for review alignment in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T010 Record Phase 1 evidence and sign-off notes in specs/009-streamlit-playground-dashboard/research.md.

**Acceptance Check**: Backend paths, panel map, feed strategy, and presentation-only constraints are explicitly documented and aligned with constitution principles.

---

## Phase 2: Dashboard foundation

**Purpose**: Implement Streamlit shell, shared data access, reusable components, and presentation-only state handling.

- [x] T011 [P] Create dashboard package scaffold in src/dashboard/**init**.py.
- [x] T012 Implement dashboard data access adapter using MCP-first backend calls in src/dashboard/data_access.py.
- [x] T013 Implement reusable UI rendering helpers (status badges, recency chips, typed-error renderer, table helpers) in src/dashboard/components.py.
- [x] T014 Implement Streamlit app entrypoint and top-level layout shell in src/dashboard/streamlit_app.py.
- [x] T015 Implement non-authoritative shared dashboard state helper (selected IDs, refresh controls, last seen positions) in src/dashboard/state.py.
- [x] T016 Wire app startup environment checks (`DATABASE_URL`, backend connection warnings) in src/dashboard/streamlit_app.py.
- [x] T017 Add unit tests for data access adapter success/error mapping in tests/unit/test_dashboard_data_access.py.
- [x] T018 [P] Add unit tests for component rendering contracts (error/result/recency formatting) in tests/unit/test_dashboard_components.py.
- [x] T019 Add unit tests for state helper behavior and non-authoritative constraints in tests/unit/test_dashboard_state.py.
- [x] T020 Add lightweight integration test ensuring dashboard adapters call real MCP server methods (no direct business-rule logic in UI) in tests/integration/test_dashboard_backend_invocation.py.
- [ ] T021 Add phase acceptance verification checklist for presentation-only foundation in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T022 Record Phase 2 evidence and known constraints in specs/009-streamlit-playground-dashboard/quickstart.md.

**Acceptance Check**: Dashboard shell runs, helper modules exist, and tests verify adapters and UI helpers keep the dashboard as presentation-only.

---

## Phase 3: User Story 1 - Control panel and workflow actions (Priority: P1) 🎯 MVP

**Goal**: Provide safe controls for initializing sample input, running real workflow paths, and restarting/resuming supported flows.

**Independent Test**: From dashboard controls, initialize sample input and run workflow using real backend calls; verify persisted state changes via follow-up reads.

- [x] T023 [US1] Implement control panel section and action forms in src/dashboard/streamlit_app.py.
- [x] T024 [US1] Implement sample application initialization action adapter (MCP tool path) in src/dashboard/data_access.py.
- [x] T025 [US1] Implement real workflow trigger adapter using ordered MCP lifecycle calls in src/dashboard/data_access.py.
- [x] T026 [US1] Implement restart/resume adapter that calls only supported backend path and surfaces unsupported-state errors explicitly in src/dashboard/data_access.py.
- [x] T027 [US1] Add clear “sample input only” labeling and UX guidance in control panel UI in src/dashboard/streamlit_app.py.
- [x] T028 [US1] Render typed backend action responses and errors without transformation into fake success states in src/dashboard/components.py.
- [ ] T029 [P] [US1] Add integration test verifying initialize action creates real persisted application stream effects in tests/integration/test_dashboard_control_initialize_integration.py.
- [ ] T030 [P] [US1] Add integration test verifying workflow trigger executes real MCP lifecycle actions and returns backend-produced results in tests/integration/test_dashboard_control_workflow_integration.py.
- [ ] T031 [P] [US1] Add integration test verifying restart/resume path uses real recovered backend state and rejects unsupported states without simulation in tests/integration/test_dashboard_control_restart_resume_integration.py.
- [ ] T032 [US1] Add verification test ensuring no direct command-handler calls are made from dashboard layer in tests/unit/test_dashboard_no_domain_logic_shortcuts.py.
- [ ] T033 [US1] Add phase acceptance checklist for control actions in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T034 [US1] Record Phase 3 evidence (commands run, observed persisted outcomes) in specs/009-streamlit-playground-dashboard/quickstart.md.

**Acceptance Check**: Dashboard controls can drive real backend workflows and restart/resume behavior with no fake action path.

---

## Phase 4: User Story 2 - Event feed and live updates (Priority: P2)

**Goal**: Provide near-real-time event visibility from persisted event history with explicit refresh behavior.

**Independent Test**: Run a workflow, enable refresh, and verify event feed shows ordered persisted events with required metadata fields.

- [x] T035 [US2] Implement event feed data loader using persisted event-store reads in src/dashboard/data_access.py.
- [x] T036 [US2] Implement event feed panel in src/dashboard/streamlit_app.py with columns for event type, stream id, global position, stream position, and timestamp.
- [ ] T037 [US2] Implement event feed filtering controls (stream/event type) and pagination/cursor handling in src/dashboard/streamlit_app.py.
- [x] T038 [US2] Implement refresh/update strategy (manual refresh, auto-refresh interval, last refresh marker) in src/dashboard/streamlit_app.py and src/dashboard/state.py.
- [x] T039 [US2] Add lag/recency indicator rendering helpers for feed and panel headers in src/dashboard/components.py.
- [ ] T040 [P] [US2] Add integration test verifying event feed rows come from persisted backend state and remain globally ordered in tests/integration/test_dashboard_event_feed_persistence_integration.py.
- [ ] T041 [P] [US2] Add integration test verifying incremental feed updates use backend cursor/global position progression in tests/integration/test_dashboard_event_feed_incremental_integration.py.
- [ ] T042 [US2] Add unit test covering refresh state transitions and interval behavior in tests/unit/test_dashboard_refresh_strategy.py.
- [ ] T043 [US2] Add phase acceptance checklist for event feed visibility and refresh behavior in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T044 [US2] Record Phase 4 evidence (refresh windows, event ordering checks) in specs/009-streamlit-playground-dashboard/quickstart.md.

**Acceptance Check**: Event feed updates are near-real-time, explicitly refreshed, metadata-rich, and sourced from persisted events only.

---

## Phase 5: User Story 2 & 3 - Read-model and aggregate views (Priority: P2/P3)

**Goal**: Implement status/compliance/audit/agent/session/health/integrity/recovery panels backed by real backend views.

**Independent Test**: After running one workflow, verify all panels render backend-derived values that match persisted state and supported recovery/integrity outputs.

- [x] T045 [US2] Implement application/aggregate status panel using `ledger://applications/{id}` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [x] T046 [US2] Implement compliance panel using `ledger://applications/{id}/compliance` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [x] T047 [US2] Implement audit panel using stream-exception resource `ledger://applications/{id}/audit-trail` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [x] T048 [US2] Implement agent performance panel using `ledger://agents/{id}/performance` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [x] T049 [US2] Implement agent/session replay panel using `ledger://agents/{id}/sessions/{session_id}` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [x] T050 [US3] Implement health/lag panel using `ledger://ledger/health` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [x] T051 [US3] Implement integrity action + result panel using `run_integrity_check` in src/dashboard/streamlit_app.py and src/dashboard/data_access.py.
- [ ] T052 [US3] Add UI indicators for projection-lag and recency context across read panels in src/dashboard/components.py and src/dashboard/streamlit_app.py.
- [ ] T053 [P] [US2] Add integration test verifying status/compliance/audit/agent panels match persisted backend data for same application/session in tests/integration/test_dashboard_read_panels_consistency_integration.py.
- [ ] T054 [P] [US3] Add integration test verifying health/integrity/recovery panel data is backend-derived and actionable in tests/integration/test_dashboard_health_integrity_recovery_integration.py.
- [ ] T055 [US2] Add phase acceptance checklist for read-model and aggregate view correctness in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T056 [US3] Record Phase 5 evidence (panel snapshots + persistence cross-checks) in specs/009-streamlit-playground-dashboard/quickstart.md.

**Acceptance Check**: All required panels display real backend-backed values with clear source/recency semantics and no fabricated read-model output.

---

## Phase 6: Demo readiness and consistency

**Purpose**: Harden walkthrough quality, documentation, and scope-discipline checks for final presentation.

- [x] T057 Add explicit sample-input-only labeling and presenter hints across controls and docs in src/dashboard/streamlit_app.py and specs/009-streamlit-playground-dashboard/quickstart.md.
- [x] T058 Implement stable panel ordering, empty-state messaging, and error-state UX for demo resilience in src/dashboard/streamlit_app.py and src/dashboard/components.py.
- [x] T059 Update README.md with Streamlit dashboard startup, configuration, and walkthrough usage instructions.
- [ ] T060 Add lightweight walkthrough validation script/checklist references in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T061 [P] Add verification test ensuring dashboard never fabricates placeholder outputs when backend calls fail in tests/unit/test_dashboard_no_fake_outputs.py.
- [ ] T062 [P] Add verification test ensuring dashboard layer does not implement business rules (presentation-only boundary) in tests/unit/test_dashboard_presentation_only_boundary.py.
- [ ] T063 [P] Add repository scope check task documenting absence of bonus what-if/regulatory packaging artifacts in specs/009-streamlit-playground-dashboard/plan.md.
- [ ] T064 Run focused dashboard unit/integration verification and record command evidence in specs/009-streamlit-playground-dashboard/quickstart.md.
- [ ] T065 Re-run constitution alignment check and record final pass evidence in specs/009-streamlit-playground-dashboard/plan.md.
- [ ] T066 Mark deferred items explicitly for later features in specs/009-streamlit-playground-dashboard/quickstart.md.

**Acceptance Check**: Dashboard is presenter-ready, documented, constitution-aligned, and explicitly scoped without bonus feature creep.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies.
- **Phase 2**: Depends on Phase 1.
- **Phase 3 (US1)**: Depends on Phase 2.
- **Phase 4 (US2)**: Depends on Phase 2 and should follow basic control foundation.
- **Phase 5 (US2/US3)**: Depends on Phases 3 and 4 for complete demo data and read consistency checks.
- **Phase 6**: Depends on all prior phases.

### User Story Dependencies

- **US1 (control/workflow actions)**: Foundational for generating demo state.
- **US2 (event feed and read views)**: Depends on backend state from US1 for full walkthrough.
- **US3 (health/integrity/recovery visibility)**: Can be implemented after Phase 2, but final validation depends on exercised flows.

### Dependency Graph

- US1 -> US2
- US1 -> US3
- US2 -> Phase 6 demo consistency checks

---

## Parallel Execution Examples

### US1 parallel opportunities

- Run together: T029, T030, T031 after T023–T028 are stable.

### US2 parallel opportunities

- Run together: T040, T041, T042 after T035–T039 are implemented.
- Run together: T053 with non-overlapping panel assertions once T045–T052 are complete.

### US3 parallel opportunities

- Run together: T054 and T052 once health/integrity/recovery wiring exists.

---

## Implementation Strategy

### MVP First (US1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (control panel + real workflow actions).
3. Validate persisted action effects and no-fake-execution behavior.

### Incremental Delivery

1. Deliver US1 action controls.
2. Deliver US2 event feed and read panels.
3. Deliver US3 health/integrity/recovery visibility.
4. Finalize demo readiness and docs in Phase 6.

### Deferred to Later Features

- bonus what-if workflow packaging
- regulatory packaging automation
- any feature that moves business-rule enforcement into Streamlit
