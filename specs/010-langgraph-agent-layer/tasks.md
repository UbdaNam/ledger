# Tasks: LangGraph Agent Execution Layer

**Input**: Design documents from /specs/010-langgraph-agent-layer/
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/agent-execution-interface-contract.md, quickstart.md

**Tests**: Unit and integration tests are REQUIRED by spec (FR-012, CA-005), including persistence-backed verification.

**Organization**: Tasks are grouped by requested phase sequence and mapped to user stories where applicable.

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Review and orchestration alignment

**Purpose**: Re-validate current system boundaries and lock orchestration mappings before implementation.

- [x] T001 Review MCP write tool contracts and typed error envelopes in src/mcp/tools.py; document node-to-tool mapping in specs/010-langgraph-agent-layer/research.md.
- [x] T002 Review MCP read resources and payload expectations in src/mcp/resources.py; document stage read dependencies in specs/010-langgraph-agent-layer/research.md.
- [x] T003 Review Gas Town recovery semantics in src/integrity/gas_town.py and capture resume gate rules in specs/010-langgraph-agent-layer/plan.md.
- [x] T004 [P] Review current dashboard workflow initiation path in src/dashboard/data_access.py and src/dashboard/streamlit_app.py; record replacement points in specs/010-langgraph-agent-layer/plan.md.
- [x] T005 [P] Review projection/read availability and lag surfaces in src/projections/daemon.py, src/projections/application_summary.py, src/projections/agent_performance.py, and src/projections/compliance_audit.py; record read-model constraints in specs/010-langgraph-agent-layer/research.md.
- [x] T006 Define workflow-to-node mapping (credit, fraud, compliance, decision orchestration) in specs/010-langgraph-agent-layer/contracts/agent-execution-interface-contract.md.
- [x] T007 Define graph state boundaries (persisted history inputs vs transient runtime state) in specs/010-langgraph-agent-layer/data-model.md.
- [x] T008 Add explicit no-second-source-of-truth guardrails for LangGraph runtime in specs/010-langgraph-agent-layer/plan.md.
- [x] T009 Add Phase 1 review acceptance checklist and evidence placeholders in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T010 Record Phase 1 findings and alignment sign-off notes in specs/010-langgraph-agent-layer/research.md.

**Acceptance Check**: MCP/Gas Town/dashboard/projection paths and graph-state boundaries are explicitly documented with no ambiguity around authoritative state.

---

## Phase 2: LangGraph foundation

**Purpose**: Establish orchestration package, state model, and execution entrypoints while preserving system truth boundaries.

- [x] T011 Create orchestration package scaffold in src/agents/**init**.py.
- [x] T012 Implement graph state types and validation helpers in src/agents/state.py.
- [x] T013 Implement graph topology and transition wiring in src/agents/graph.py.
- [x] T014 Implement runtime entrypoints (`execute_agent_workflow`, `resume_agent_workflow`) in src/agents/runtime.py.
- [x] T015 [P] Implement MCP adapter wrapper (`call_tool`, `read_resource`) in src/agents/mcp_adapter.py.
- [x] T016 [P] Implement graph state initialization helper (start vs resume modes) in src/agents/runtime.py.
- [x] T017 Add explicit truth-boundary assertions preventing graph state promotion to authoritative status in src/agents/state.py.
- [x] T018 Add runtime checks that block direct event store writes from orchestration layer in src/agents/runtime.py.
- [x] T019 [P] Add unit tests for graph state initialization and boundary assertions in tests/unit/test_agents_state.py.
- [x] T020 Add unit tests for graph construction, required nodes, and valid transitions in tests/unit/test_agents_graph.py.
- [x] T021 Add Phase 2 acceptance checklist and evidence placeholders in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T022 Record foundational implementation notes and guardrail evidence in specs/010-langgraph-agent-layer/plan.md.

**Acceptance Check**: `src/agents/graph.py` and `src/agents/state.py` are operational, runtime entrypoints are wired, and truth-boundary safeguards are test-covered.

---

## Phase 3: Agent nodes and MCP integration (User Story 1, Priority: P1) 🎯 MVP

**Goal**: Execute real stage workflows through MCP-backed nodes with persisted outcomes and no direct persistence bypass.

**Independent Test**: Run workflow entrypoint for a valid application/session and verify persisted stage outcomes are queryable via MCP resources.

- [x] T023 [US1] Implement credit analysis node in src/agents/nodes.py using MCP-backed operations.
- [x] T024 [US1] Implement fraud screening node in src/agents/nodes.py using MCP-backed operations.
- [x] T025 [US1] Implement compliance check node in src/agents/nodes.py using MCP-backed operations.
- [x] T026 [US1] Implement decision orchestration node in src/agents/nodes.py using MCP-backed operations.
- [x] T027 [US1] Wire nodes into graph execution path with deterministic stage ordering in src/agents/graph.py.
- [x] T028 [US1] Enforce node adapter usage (no raw event-store access) in src/agents/nodes.py and src/agents/mcp_adapter.py.
- [x] T029 [US1] Add defensive guard that raises explicit failure when a node attempts direct persistence shortcuts in src/agents/runtime.py.
- [x] T030 [P] [US1] Add unit tests for node MCP tool/resource invocation contracts in tests/unit/test_agents_nodes.py.
- [x] T031 [P] [US1] Add unit tests for typed node failure propagation and stage result envelopes in tests/unit/test_agents_nodes.py.
- [x] T032 [P] [US1] Add integration test for full MCP-backed stage execution with persisted event verification in tests/integration/test_agents_execution_integration.py.
- [x] T033 [US1] Add integration test asserting no node writes directly to event store by validating orchestration call path boundaries in tests/integration/test_agents_execution_integration.py.
- [x] T034 [US1] Add Phase 3 acceptance checklist and evidence capture steps in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T035 [US1] Record MVP execution evidence (commands, outputs, persisted checks) in specs/010-langgraph-agent-layer/quickstart.md.

**Acceptance Check**: All required nodes execute through MCP paths, persist real outcomes, and enforce no direct event-store writes from nodes.

---

## Phase 4: LLM integration and prompting boundaries (User Story 1 continuation)

**Goal**: Add bounded LLM reasoning for orchestration while preserving handler/aggregate authority and MCP-driven execution.

**Independent Test**: Execute workflow with LLM-enabled reasoning and verify stage mutations still occur only through MCP tool paths with explicit confidence handling.

- [x] T036 [US1] Implement provider-agnostic LLM client abstraction and configuration loading in src/agents/llm_client.py.
- [x] T037 [US1] Integrate LLM reasoning calls into orchestration decision points in src/agents/nodes.py.
- [x] T038 [US1] Define structured prompt templates and output schema validation in src/agents/llm_client.py.
- [x] T039 [US1] Enforce prompting/tool boundaries so business-rule checks remain in handlers/aggregates in src/agents/nodes.py and src/agents/runtime.py.
- [x] T040 [US1] Implement low-confidence and insufficient-information safe outcomes (`stopped`/`reconciliation-required`) in src/agents/nodes.py.
- [x] T041 [US1] Persist LLM advisory trace as non-authoritative execution metadata in src/agents/state.py.
- [x] T042 [P] [US1] Add unit tests for prompt contract parsing and boundary enforcement in tests/unit/test_agents_llm_boundaries.py.
- [x] T043 [P] [US1] Add unit tests for low-confidence/insufficient-information safe-stop behavior in tests/unit/test_agents_llm_boundaries.py.
- [x] T044 [P] [US1] Add integration test ensuring LLM-enabled execution still uses MCP-driven mutations and no hardcoded fake outputs in tests/integration/test_agents_execution_integration.py.
- [x] T045 [US1] Add Phase 4 acceptance checklist and evidence placeholders in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T046 [US1] Record LLM boundary validation evidence and configuration notes in specs/010-langgraph-agent-layer/research.md.

**Acceptance Check**: LLM assists reasoning only; all domain mutations remain MCP/handler-driven with safe behavior under low confidence.

---

## Phase 5: Failure-safe execution and recovery (User Story 2, Priority: P2)

**Goal**: Implement explicit failure paths and safe resume from persisted history via Gas Town reconstruction.

**Independent Test**: Interrupt a session, invoke resume, and verify either safe continuation from persisted history or explicit reconciliation-required stop.

- [x] T047 [US2] Implement node/tool failure classification and stop policies in src/agents/runtime.py.
- [x] T048 [US2] Implement typed failure envelope propagation from node/runtime outputs in src/agents/runtime.py.
- [x] T049 [US2] Integrate `reconstruct_agent_context` gate for resume requests in src/agents/runtime.py.
- [x] T050 [US2] Implement `READY_TO_CONTINUE` stage resume logic from reconstructed checkpoint in src/agents/runtime.py.
- [x] T051 [US2] Implement `NEEDS_RECONCILIATION` stop/reconciliation path in src/agents/runtime.py.
- [x] T052 [US2] Add explicit idempotency handling for repeated resume attempts in src/agents/runtime.py.
- [x] T053 [P] [US2] Add unit tests for failure classification and stop-condition transitions in tests/unit/test_agents_runtime_failures.py.
- [x] T054 [P] [US2] Add unit tests for resume gate outcomes (`READY_TO_CONTINUE` vs `NEEDS_RECONCILIATION`) in tests/unit/test_agents_runtime_failures.py.
- [x] T055 [P] [US2] Add integration test for interruption + safe resume from persisted session history in tests/integration/test_agents_resume_integration.py.
- [x] T056 [P] [US2] Add integration test for unsafe partial state forcing reconciliation stop (no fake continuation) in tests/integration/test_agents_resume_integration.py.
- [x] T057 [US2] Add integration test for repeated resume request idempotency behavior in tests/integration/test_agents_resume_integration.py.
- [x] T058 [US2] Add Phase 5 acceptance checklist and evidence placeholders in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T059 [US2] Record recovery/failure evidence and reconciliation guidance in specs/010-langgraph-agent-layer/quickstart.md.

**Acceptance Check**: Failure and resume behavior is explicit, typed, persistence-backed, and never fabricates safe continuation.

---

## Phase 6: Dashboard integration (User Story 3, Priority: P3)

**Goal**: Route dashboard workflow actions to the real graph runtime and display real execution progress/outcomes.

**Independent Test**: Start execution from dashboard controls and confirm resulting persisted outcomes match direct runtime invocation behavior.

- [x] T060 [US3] Add dashboard adapter methods for graph start/resume entrypoints in src/dashboard/data_access.py.
- [x] T061 [US3] Replace placeholder workflow action path with runtime graph invocation in src/dashboard/streamlit_app.py.
- [x] T062 [US3] Wire dashboard status/event panels to render graph execution progress from real backend reads in src/dashboard/streamlit_app.py.
- [x] T063 [US3] Add typed execution/result rendering helpers for graph outcomes in src/dashboard/components.py.
- [x] T064 [US3] Add guardrails preventing dashboard fallback to synthetic/placeholder completion in src/dashboard/data_access.py.
- [x] T065 [P] [US3] Add integration test verifying dashboard initiation routes through real graph runtime path in tests/integration/test_dashboard_agents_integration.py.
- [x] T066 [P] [US3] Add integration test verifying dashboard panels reflect persisted execution progress and failures accurately in tests/integration/test_dashboard_agents_integration.py.
- [x] T067 [US3] Add unit test ensuring dashboard layer does not bypass runtime/MCP boundaries in tests/unit/test_dashboard_agents_boundary.py.
- [x] T068 [US3] Add Phase 6 acceptance checklist and evidence placeholders in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T069 [US3] Record dashboard-to-runtime parity evidence (direct vs dashboard initiation) in specs/010-langgraph-agent-layer/quickstart.md.

**Acceptance Check**: Dashboard initiation uses the same real orchestration path as backend runtime and surfaces honest persisted progress/failure states.

---

## Phase 7: Documentation and consistency

**Purpose**: Finalize docs, architecture consistency, and scope discipline for presentable delivery.

- [x] T070 Update runtime setup and LLM configuration instructions in README.md.
- [x] T071 Update graph startup/use and dashboard workflow guidance in README.md.
- [x] T072 [P] Update orchestration architecture notes in DESIGN.md.
- [x] T073 [P] Update domain-boundary explanation for orchestration vs handlers in DOMAIN_NOTES.md.
- [x] T074 Add explicit “out of scope” and deferred-feature section in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T075 Add explicit verification step confirming no bonus what-if/regulatory packaging artifacts were introduced in specs/010-langgraph-agent-layer/plan.md.
- [x] T076 [P] Run full feature test suite and record command/output evidence in specs/010-langgraph-agent-layer/quickstart.md.
- [x] T077 Re-run constitution alignment checks and record final pass evidence in specs/010-langgraph-agent-layer/plan.md.
- [x] T078 Record deferred backlog items for later features in specs/010-langgraph-agent-layer/tasks.md.

**Acceptance Check**: Documentation is complete, architecture boundaries are explicit, scope discipline is verified, and deferred work is clearly marked.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies.
- **Phase 2**: Depends on Phase 1 outputs.
- **Phase 3 (US1)**: Depends on Phase 2.
- **Phase 4 (US1 continuation)**: Depends on core node integration from Phase 3.
- **Phase 5 (US2)**: Depends on Phases 2–4.
- **Phase 6 (US3)**: Depends on Phase 3 runtime entrypoints and Phase 5 failure contracts.
- **Phase 7**: Depends on all prior phases.

### User Story Dependencies

- **US1 (P1)**: Starts after foundation (Phase 2); delivers MVP orchestration path.
- **US2 (P2)**: Depends on US1 runtime behavior and adds safe failure/resume semantics.
- **US3 (P3)**: Depends on US1 runtime and uses US2 stop/resume outcomes for honest dashboard behavior.

### Dependency Graph

- US1 → US2
- US1 → US3
- US2 → US3 (for resume/failure status surfaces)

---

## Parallel Execution Examples

### US1 parallel opportunities

- Run together: T030, T031, T032 after T023–T029 complete.
- Run together: T042, T043, T044 after T036–T041 complete.

### US2 parallel opportunities

- Run together: T053, T054 after T047–T052 complete.
- Run together: T055, T056 once resume gate logic is implemented.

### US3 parallel opportunities

- Run together: T065, T066, T067 after T060–T064 complete.

---

## Implementation Strategy

### MVP First (US1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 and Phase 4 (US1 orchestration + bounded LLM).
3. Validate persistence-backed execution and no-fake-output behavior.
4. Stop and demo MVP before moving to recovery/dashboard integration.

### Incremental Delivery

1. Deliver US1 orchestration and MCP-backed execution.
2. Deliver US2 failure-safe resume and reconciliation behavior.
3. Deliver US3 dashboard runtime integration and progress visibility.
4. Finalize documentation and scope guardrails in Phase 7.

### Deferred to Later Features (Explicit)

- Bonus what-if packaging workflows.
- Regulatory packaging workflows.
- Any architecture that promotes LangGraph or dashboard state to source-of-truth.
- Advanced optimization/horizontal scaling beyond feature acceptance criteria.

---

## Notes

- [P] tasks = different files, no blocking dependency on incomplete tasks.
- [US1]/[US2]/[US3] labels map tasks to feature user stories for traceability.
- Tests must validate real persistence-backed outcomes where specified; do not use placeholder completion paths.
- Keep orchestration focused on control flow; domain rules remain in existing handlers/aggregates.
