# Feature Specification: LangGraph Agent Execution Layer

**Feature Branch**: `010-langgraph-agent-layer`  
**Created**: 2026-03-25  
**Status**: Draft  
**Input**: User description: "Build the LangGraph Agent Execution Layer on top of the Ledger with real MCP-based execution, safe recovery, and dashboard integration."

## User Scenarios & Testing _(mandatory)_

### User Story 1 - Run audited agent workflows end-to-end (Priority: P1)

An operator can start a real agent workflow for an application, and the workflow executes required stages (credit, fraud, compliance, and decision orchestration) through the existing system interface while producing persisted history.

**Why this priority**: This is the primary value of the feature. Without real end-to-end execution, the platform is not truly agentic.

**Independent Test**: Start a workflow for a valid application/session and confirm that required stage outcomes are persisted, queryable, and auditable.

**Acceptance Scenarios**:

1. **Given** a valid application and session context, **When** an operator starts agent execution, **Then** the system runs all required workflow stages and persists resulting events through existing write paths.
2. **Given** a completed execution, **When** read views are refreshed, **Then** workflow outcomes are visible through existing query resources with traceable history.

---

### User Story 2 - Recover safely after interruptions (Priority: P2)

An operator can resume interrupted agent sessions from persisted history so work can continue safely, or stop with explicit reconciliation guidance when reconstruction indicates risk.

**Why this priority**: Safe recovery protects audit integrity and prevents hidden data corruption or fabricated continuation.

**Independent Test**: Interrupt an in-progress session, trigger resume, and verify the system reconstructs state from persisted history and either continues safely or stops explicitly.

**Acceptance Scenarios**:

1. **Given** an interrupted session with sufficient persisted history, **When** resume is requested, **Then** the system reconstructs execution context and continues from the correct next stage.
2. **Given** an interrupted session with partial or unsafe reconstructed state, **When** resume is requested, **Then** the system halts continuation and returns an explicit reconciliation-required outcome.

---

### User Story 3 - Trigger real agent execution from the dashboard (Priority: P3)

An operator can initiate workflow execution from the dashboard, and the dashboard triggers the real agent layer rather than a placeholder flow.

**Why this priority**: This ensures the user-facing experience matches actual production behavior and avoids demo-only logic.

**Independent Test**: Start execution from the dashboard and verify the resulting persisted outcomes match the same backend behavior as direct orchestration calls.

**Acceptance Scenarios**:

1. **Given** the dashboard is connected to the backend, **When** the operator starts workflow execution, **Then** the request runs through the real agent orchestration layer and produces persisted events.
2. **Given** an orchestration failure, **When** the dashboard receives the result, **Then** it surfaces explicit failure details without fabricating a successful state.

---

### Edge Cases

- What happens when a workflow stage returns a non-retryable domain rejection?
- How does the system behave when required session context is missing at execution start?
- What happens if the same resume request is issued multiple times for the same interrupted session?
- How does the system respond when reads used for next-action decisions are stale or unavailable?
- What happens when an execution is interrupted after some stages have persisted and before downstream stages begin?

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001**: The system MUST provide an agent orchestration layer that executes required workflow stages for credit analysis, fraud screening, compliance checking, and decision orchestration.
- **FR-002**: The system MUST start agent sessions through the existing real session-start path before stage execution begins.
- **FR-003**: The orchestration layer MUST invoke existing system interface operations for writes and reads and MUST NOT bypass those interfaces to mutate persisted data directly.
- **FR-004**: Each execution stage MUST produce explicit success or failure outcomes and preserve typed failure details for downstream handling.
- **FR-005**: Agent execution MUST persist real events through existing write paths so history remains auditable and replayable.
- **FR-006**: The orchestration layer MUST use persisted state and available read views to determine safe next actions.
- **FR-007**: The system MUST support interruption-safe resume by reconstructing session context from persisted history before continuation.
- **FR-008**: If reconstructed state is partial, conflicting, or unsafe, the system MUST stop continuation and return explicit reconciliation-required status.
- **FR-009**: The orchestration layer MUST keep business-rule enforcement in existing domain components and MUST NOT duplicate those rules in orchestration logic.
- **FR-010**: Dashboard-initiated workflow execution MUST route through the same real orchestration layer used by non-dashboard initiation.
- **FR-011**: The system MUST expose execution progress and outcomes in a form that can be surfaced by existing read/query surfaces without introducing a second source of truth.
- **FR-012**: The system MUST provide automated tests covering successful execution flow, explicit failure handling, and interruption/resume behavior.
- **FR-013**: The feature MUST exclude bonus what-if or regulatory packaging work.
- **FR-014**: The system MUST avoid fabricated decisions, fabricated progress, or fabricated successful outcomes under all failure conditions.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: All authoritative execution state is derived from persisted events and query views backed by persisted events; orchestration state is transient and non-authoritative.
- **CA-002 Real Execution**: Workflow outputs come from real execution through existing interface operations; no synthetic success path is allowed.
- **CA-003 Domain Enforcement**: Domain invariants and acceptance/rejection logic remain in existing domain handlers and aggregates; orchestration only coordinates execution order and control flow.
- **CA-004 CQRS Boundaries**: Write actions remain on command/write paths and read decisions use query/read paths; read models remain non-authoritative.
- **CA-005 Test Evidence**: Automated evidence includes successful stage execution, typed failure propagation, interruption/resume reconstruction, and unsafe-state stop behavior.
- **CA-006 Evolution Safety**: Feature behavior must remain replay-safe over historical data and avoid any historical event rewrite.
- **CA-007 Delivery Scope**: Deliverables are limited to real orchestration, safe recovery, and dashboard initiation integration; bonus packaging capabilities are explicitly out of scope.

### Key Entities _(include if feature involves data)_

- **AgentExecutionRequest**: A request to run or resume an agent workflow for a specific application/session pair, including initiation mode and correlation context.
- **AgentExecutionStageResult**: A structured stage outcome with status, typed failure details (if any), and trace linkage to persisted history.
- **AgentExecutionSessionView**: A non-authoritative runtime snapshot describing current stage, remaining work, and last observed persisted checkpoint.
- **RecoveryAssessment**: A reconstruction outcome that classifies a session as resumable, completed, blocked, or reconciliation-required based on persisted history.
- **DashboardExecutionCommand**: A dashboard-initiated execution intent that routes through the same backend orchestration path as direct execution.

### Assumptions

- Existing command/write and query/read interfaces remain available and stable enough for orchestration usage.
- Session reconstruction from persisted history is available for determining safe resume behavior.
- Runtime model reasoning may vary, but final domain acceptance is always determined by domain components and persisted outcomes.
- Operational environments provide required configuration for real execution and persistence.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: At least 95% of valid workflow initiation requests complete all required stages without manual intervention in controlled test runs.
- **SC-002**: 100% of completed workflow runs produce persisted, queryable history that includes traceable stage outcomes.
- **SC-003**: 100% of interruption/resume tests either continue from correctly reconstructed context or stop with explicit reconciliation-required status; none silently continue in unsafe state.
- **SC-004**: Dashboard-triggered workflow initiation produces the same persisted execution outcomes as direct orchestration initiation for equivalent inputs.
- **SC-005**: 100% of tested failure scenarios surface explicit typed failures without fabricated success states.
