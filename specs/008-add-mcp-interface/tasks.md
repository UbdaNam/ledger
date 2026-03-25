# Tasks: MCP Server & Tool/Resource Interface

**Input**: Design documents from /specs/008-add-mcp-interface/
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/mcp-interface-contract.md

**Tests**: Unit and real PostgreSQL-backed integration tests are REQUIRED for this feature.

**Organization**: Tasks are grouped by requested phase sequence and mapped to user stories where applicable.

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Review and interface design alignment

**Purpose**: Validate existing command/query architecture and lock MCP interface mapping before implementation.

- [ ] T001 Review command handler coverage and lifecycle invariants in src/commands/handlers.py and record MCP mapping notes in specs/008-add-mcp-interface/research.md.
- [ ] T002 Review aggregate exception boundaries in src/aggregates/loan_application.py, src/aggregates/agent_session.py, src/aggregates/compliance_record.py, and src/aggregates/audit_ledger.py; record exception policy notes in specs/008-add-mcp-interface/research.md.
- [ ] T003 Review projection read models and daemon checkpoint flow in src/projections/application_summary.py, src/projections/agent_performance.py, src/projections/compliance_audit.py, and src/projections/daemon.py; record resource loading decisions in specs/008-add-mcp-interface/plan.md.
- [ ] T004 [P] Review metadata normalization/trace propagation in src/event_store.py and src/commands/compliance_audit_support.py; record traceability requirements in specs/008-add-mcp-interface/research.md.
- [ ] T005 [P] Map required MCP tools to concrete command operations in specs/008-add-mcp-interface/contracts/mcp-interface-contract.md.
- [ ] T006 [P] Map required MCP resources to projection-backed or stream-exception loads in specs/008-add-mcp-interface/data-model.md.
- [ ] T007 Define shared MCP success envelope and typed error envelope in specs/008-add-mcp-interface/contracts/mcp-interface-contract.md.
- [ ] T008 Record Phase 1 acceptance evidence (tool/resource mapping, metadata policy, exception policy) in specs/008-add-mcp-interface/quickstart.md.

---

## Phase 2: MCP server foundation

**Purpose**: Implement MCP bootstrap and registration using real system components.

- [ ] T009 [P] Add unit test skeleton for MCP server initialization and registry wiring in tests/unit/test_mcp_server.py.
- [ ] T010 [P] Create MCP package export scaffold in src/mcp/**init**.py.
- [ ] T011 Implement MCP server facade and dependency container in src/mcp/server.py.
- [ ] T012 Implement MCP tool/resource registration bootstrap in src/mcp/server.py.
- [ ] T013 Ensure server dependency wiring uses real EventStore, projection loaders, and integrity services (no duplicated business logic) in src/mcp/server.py.
- [ ] T014 [P] Add tests for server initialization failure modes (missing deps/invalid wiring) in tests/unit/test_mcp_server.py.
- [ ] T015 Add integration check for tool/resource registration correctness in tests/integration/test_mcp_server_registration_integration.py.
- [ ] T016 Record Phase 2 acceptance evidence (server boot + registration correctness) in specs/008-add-mcp-interface/quickstart.md.

**Checkpoint**: MCP server can initialize and register tool/resource surfaces with real dependencies.

---

## Phase 3: MCP tools

**Purpose**: Implement full command-side MCP tool surface with typed schemas, typed errors, and real event persistence.

- [ ] T017 [P] [US1] Add tool request/response schema unit tests in tests/unit/test_mcp_tools_schema.py.
- [ ] T018 [P] [US3] Add typed error mapping unit tests in tests/unit/test_mcp_tools_errors.py.
- [ ] T019 [US1] Implement MCP tool schema definitions and validators in src/mcp/tools.py.
- [ ] T020 [US1] Implement `submit_application` tool adapter to real command handler path in src/mcp/tools.py.
- [ ] T021 [US1] Implement `record_credit_analysis` tool adapter to real command handler path in src/mcp/tools.py.
- [ ] T022 [US1] Add narrowly scoped command model/handler support for MCP `record_fraud_screening` in src/commands/models.py and src/commands/handlers.py.
- [ ] T023 [US1] Implement `record_fraud_screening` tool adapter using real command path in src/mcp/tools.py.
- [ ] T024 [US1] Implement `record_compliance_check` tool adapter to real command handler path in src/mcp/tools.py.
- [ ] T025 [US1] Add narrowly scoped command model/handler support for MCP `generate_decision` in src/commands/models.py and src/commands/handlers.py.
- [ ] T026 [US1] Implement `generate_decision` tool adapter using real command path in src/mcp/tools.py.
- [ ] T027 [US1] Add narrowly scoped command model/handler support for MCP `record_human_review` in src/commands/models.py and src/commands/handlers.py.
- [ ] T028 [US1] Implement `record_human_review` tool adapter using real command path in src/mcp/tools.py.
- [ ] T029 [US1] Add narrowly scoped command model/handler support for MCP `start_agent_session` in src/commands/models.py and src/commands/handlers.py.
- [ ] T030 [US1] Implement `start_agent_session` tool adapter using real command path in src/mcp/tools.py.
- [ ] T031 [US1] Implement `run_integrity_check` tool adapter using real integrity verification path in src/mcp/tools.py.
- [ ] T032 [US3] Add explicit LLM-facing precondition metadata for every tool in src/mcp/tools.py.
- [ ] T033 [US3] Implement shared typed success and typed error envelope builders in src/mcp/tools.py.
- [ ] T034 [P] [US3] Add unit tests for precondition documentation presence/shape in tests/unit/test_mcp_tools_preconditions.py.
- [ ] T035 [US1] Add integration tests proving MCP tools append real persisted events through real handlers in tests/integration/test_mcp_tools_execution_integration.py.
- [ ] T036 [US3] Add integration tests for structured error responses on invalid lifecycle order and invalid identifiers in tests/integration/test_mcp_tools_error_integration.py.
- [ ] T037 [US1] Record Phase 3 acceptance evidence (all required tools + real persistence path) in specs/008-add-mcp-interface/quickstart.md.

**Checkpoint**: All required MCP tools exist, validate input, return typed outputs, and execute real command logic.

---

## Phase 4: MCP resources

**Purpose**: Implement query-side MCP resources with projection-first policy and explicit direct-stream exceptions.

- [ ] T038 [P] [US2] Add resource URI parsing and dispatch unit tests in tests/unit/test_mcp_resources_routing.py.
- [ ] T039 [P] [US2] Add resource output schema unit tests in tests/unit/test_mcp_resources_schema.py.
- [ ] T040 [US2] Implement core MCP resource router and URI handlers in src/mcp/resources.py.
- [ ] T041 [US2] Implement projection-backed loader for `ledger://applications/{id}` in src/mcp/resources.py.
- [ ] T042 [US2] Implement projection-backed loader for `ledger://applications/{id}/compliance` in src/mcp/resources.py.
- [ ] T043 [US2] Implement direct-stream exception loader for `ledger://applications/{id}/audit-trail` in src/mcp/resources.py.
- [ ] T044 [US2] Implement projection-backed loader for `ledger://agents/{id}/performance` in src/mcp/resources.py.
- [ ] T045 [US2] Implement direct-stream exception loader for `ledger://agents/{id}/sessions/{session_id}` in src/mcp/resources.py.
- [ ] T046 [US2] Implement projection/checkpoint-backed loader for `ledger://ledger/health` in src/mcp/resources.py.
- [ ] T047 [US2] Enforce projection-first policy and explicit exception tagging (`loaded_from`) in src/mcp/resources.py.
- [ ] T048 [US2] Add integration tests for projection-backed resources returning persisted read-model state in tests/integration/test_mcp_resources_projection_integration.py.
- [ ] T049 [US2] Add integration tests for direct-stream exception resources returning authoritative event history in tests/integration/test_mcp_resources_stream_exceptions_integration.py.
- [ ] T050 [US2] Add integration tests for resource correctness under projection lag and after daemon catch-up in tests/integration/test_mcp_resources_lag_behavior_integration.py.
- [ ] T051 [US2] Record Phase 4 acceptance evidence (resource policy correctness + output alignment) in specs/008-add-mcp-interface/quickstart.md.

**Checkpoint**: All required resources are available and follow projection-first CQRS read policy with explicit exceptions.

---

## Phase 5: MCP lifecycle integration

**Purpose**: Prove full lifecycle can run through MCP interface only and verify persisted trace correctness.

- [ ] T052 [P] [US1] Add lifecycle scenario fixture builders for MCP-only execution in tests/fixtures/mcp_lifecycle.py.
- [ ] T053 [US1] Implement end-to-end MCP-only lifecycle test in tests/test_mcp_lifecycle.py.
- [ ] T054 [US1] In tests/test_mcp_lifecycle.py, drive sequence: `start_agent_session` -> `submit_application` -> `record_credit_analysis` -> `record_fraud_screening` -> `record_compliance_check` -> `generate_decision` -> `record_human_review`.
- [ ] T055 [US2] In tests/test_mcp_lifecycle.py, query and assert `ledger://applications/{id}/compliance` result correctness.
- [ ] T056 [US1] In tests/test_mcp_lifecycle.py, assert no direct command-handler invocation is used outside MCP tool interface.
- [ ] T057 [US1] In tests/test_mcp_lifecycle.py, assert persisted event chronology and stream versions reflect lifecycle transitions.
- [ ] T058 [US3] In tests/test_mcp_lifecycle.py, assert trace metadata coherence (`correlation_id`/`causation_id`) across persisted events and resource outputs.
- [ ] T059 [US1] Record Phase 5 acceptance evidence (MCP-only lifecycle completion) in specs/008-add-mcp-interface/quickstart.md.

**Checkpoint**: Full loan lifecycle is demonstrably executable through MCP only.

---

## Phase 6: Error handling and LLM-compatibility verification

**Purpose**: Ensure failures are machine-reasonable and tool metadata is LLM-usable.

- [ ] T060 [P] [US3] Add tests verifying each required tool includes explicit precondition documentation fields in tests/unit/test_mcp_tools_precondition_docs.py.
- [ ] T061 [P] [US3] Add tests verifying typed error payload includes `error_type`, `error_code`, and `suggested_action` where applicable in tests/unit/test_mcp_error_contract.py.
- [ ] T062 [US3] Add integration tests demonstrating machine-reasonable failure paths (not just prose messages) in tests/integration/test_mcp_failure_reasoning_integration.py.
- [ ] T063 [US3] Add integration tests for retryable vs non-retryable error semantics in tests/integration/test_mcp_error_retryability_integration.py.
- [ ] T064 [US3] Record Phase 6 acceptance evidence (LLM-compatibility and structured error quality) in specs/008-add-mcp-interface/quickstart.md.

**Checkpoint**: MCP failure contracts are structured for autonomous client reasoning.

---

## Phase 7: Documentation and consistency

**Purpose**: Finalize docs, usability guidance, and strict scope-discipline verification.

- [ ] T065 Update MCP architecture explanation in DESIGN.md with tool/resource separation and error model notes.
- [ ] T066 Update DOMAIN_NOTES.md with MCP CQRS boundary and direct-stream exception policy.
- [ ] T067 Update README.md with MCP startup/usage flow, required tools/resources list, and test commands.
- [ ] T068 [P] Record deferred-scope section (Streamlit, LangGraph UI, bonus packaging) in specs/008-add-mcp-interface/quickstart.md.
- [ ] T069 [P] Verify and record that no accidental deferred-scope implementation exists in src/ and tests/ within specs/008-add-mcp-interface/plan.md.
- [ ] T070 [P] Run focused MCP unit/integration/lifecycle tests and record command evidence in specs/008-add-mcp-interface/quickstart.md.
- [ ] T071 Re-check constitution alignment and record final pass evidence in specs/008-add-mcp-interface/plan.md.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies.
- **Phase 2**: Depends on Phase 1.
- **Phase 3**: Depends on Phase 2.
- **Phase 4**: Depends on Phase 2 (resource router/server wiring available).
- **Phase 5**: Depends on Phases 3 and 4.
- **Phase 6**: Depends on Phase 3 and Phase 5.
- **Phase 7**: Depends on all prior phases.

### User Story Dependencies

- **US1 (MCP tools + lifecycle execution)**: Phases 3 and 5.
- **US2 (MCP resources + read correctness)**: Phase 4 and lifecycle read assertions in Phase 5.
- **US3 (structured errors + LLM compatibility)**: Phase 3 metadata/error contract + Phase 6 hardening.

### Dependency Graph

- US1 -> US2 (for lifecycle verification reads)
- US1 -> US3 (error and precondition handling on command paths)
- US2 independent for resource-only verification after foundation

---

## Parallel Execution Examples

### US1 parallel opportunities

- Run together: T022, T025, T027, T029 (narrowly scoped command support additions in shared module regions after conflict planning).
- Run together: T035 and T036 after core tool implementation is stable.

### US2 parallel opportunities

- Run together: T038 and T039 for routing/schema tests.
- Run together: T048 and T049 after resource handlers are complete.

### US3 parallel opportunities

- Run together: T060 and T061 for precondition/error contract verification.
- Run together: T062 and T063 after failure envelope is finalized.

---

## Implementation Strategy

### MVP First (US1)

1. Complete Phases 1 and 2.
2. Complete Phase 3 core tools with typed success/error envelopes.
3. Complete Phase 5 MCP-only lifecycle test.
4. Validate lifecycle persistence and trace correctness.

### Incremental Delivery

1. Deliver US1 command-side MCP tool flow.
2. Deliver US2 projection-first and stream-exception resources.
3. Deliver US3 LLM-compatibility and machine-reasonable failure handling.
4. Finalize docs and constitutional evidence in Phase 7.

### Deferred to Later Features

- Streamlit/dashboard implementation details.
- LangGraph UI orchestration wiring.
- Bonus what-if/regulatory packaging workflows.
