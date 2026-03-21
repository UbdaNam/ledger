# Feature Specification: Minimum Domain Slice

**Feature Branch**: `002-minimum-domain-slice`  
**Created**: 2026-03-21  
**Status**: Draft  
**Input**: User description: "Build Feature 2 as the first domain behavior layer on top of Event Store Core with LoanApplication and AgentSession aggregates plus minimum command handlers."

## User Scenarios & Testing _(mandatory)_

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - Submit Application Through Domain Rules (Priority: P1)

As a loan workflow operator, I need application submission to be handled by a
domain aggregate and command handler so submissions create valid domain events
through the real event store.

**Why this priority**: Submission is the minimum business entry point and must
work correctly before any downstream agent analysis behavior is meaningful.

**Independent Test**: Can be fully tested by executing `handle_submit_application`
against a real event store and verifying persisted domain events reconstruct the
expected aggregate state.

**Acceptance Scenarios**:

1. **Given** no prior events for a loan application, **When**
   `handle_submit_application` is invoked with valid input, **Then** the handler
   loads history, validates rules, appends domain events, and replayed aggregate
   state reflects a submitted application.
2. **Given** an application stream with conflicting lifecycle history, **When**
   submission is attempted again in violation of domain rules, **Then** the
   command is rejected and no invalid events are appended.

---

### User Story 2 - Enforce Context-First Credit Analysis Completion (Priority: P2)

As a multi-agent workflow owner, I need credit analysis completion to be accepted
only when agent session context exists, so analysis outcomes cannot be recorded
without valid session history.

**Why this priority**: Context-first validation prevents invalid AI workflow
transitions and protects audit trust.

**Independent Test**: Can be fully tested by replaying `AgentSession` histories
that either include or omit required context and executing
`handle_credit_analysis_completed`.

**Acceptance Scenarios**:

1. **Given** an agent session history without required context-loaded events,
   **When** `handle_credit_analysis_completed` is invoked, **Then** the command
   is rejected and no completion event is appended.
2. **Given** an agent session history with required context-loaded events,
   **When** `handle_credit_analysis_completed` is invoked, **Then** completion
   events are appended and replay confirms a valid completed state.

---

### User Story 3 - Persistence-Backed Domain Replay Confidence (Priority: P3)

As an engineering team member, I need unit and integration tests proving replay
and command handling behavior so Feature 2 is safe to extend with future domain
slices.

**Why this priority**: This is the quality gate that ensures isolated business
rules and real persistence-backed command flow both behave correctly.

**Independent Test**: Can be fully tested by running aggregate unit tests and
integration tests that execute command handlers against the real event store.

**Acceptance Scenarios**:

1. **Given** persisted domain events in the real event store, **When** command
   handlers are executed end-to-end, **Then** resulting persisted events and
   replayed states match rule expectations without fabricated outcomes.

---

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- `handle_submit_application` receives invalid business input (missing required
  fields): command is rejected with domain error and no events appended.
- Replay is executed on empty stream: aggregate returns valid initial state.
- Replay receives unknown/unexpected event type: aggregate rejects or safely
  ignores per explicit rule, without mutating invalid state.
- `handle_credit_analysis_completed` is called twice for the same session stage:
  second call is rejected if it violates lifecycle invariants.
- Session context is partially present but insufficient: completion remains
  blocked until context-first preconditions are satisfied.

## Requirements _(mandatory)_

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: The feature MUST implement these in-scope files:
  - `src/aggregates/loan_application.py`
  - `src/aggregates/agent_session.py`
  - `src/commands/handlers.py`
- **FR-002**: `LoanApplication` aggregate MUST reconstruct state by replaying
  stored events from the event store.
- **FR-003**: `LoanApplication` aggregate MUST support minimum lifecycle behavior
  required for submission and credit-analysis-related replay.
- **FR-004**: `AgentSession` aggregate MUST reconstruct state by replaying stored
  events from the event store.
- **FR-005**: `AgentSession` aggregate MUST enforce context-first validation so
  credit analysis completion is not accepted without required context history.
- **FR-006**: The system MUST provide command handler
  `handle_submit_application`.
- **FR-007**: The system MUST provide command handler
  `handle_credit_analysis_completed`.
- **FR-008**: Command handlers MUST load event history from the real event store,
  reconstruct aggregates, validate domain rules, produce domain events, and
  append those events through the real event store.
- **FR-009**: Aggregate state and command outcomes MUST come only from event
  replay and persisted event appends; fabricated state transitions are forbidden.
- **FR-010**: The event store MUST remain the sole source of truth for domain
  state.
- **FR-011**: Tests MUST include:
  - unit tests for `LoanApplication` replay and rule enforcement
  - unit tests for `AgentSession` replay and context-first validation
  - tests for command handlers
  - integration tests where command handlers run against the real event store
    and persisted events are verified
- **FR-012**: Feature scope MUST exclude ComplianceRecord, AuditLedger,
  projections, MCP, Streamlit, LangGraph, upcasting, integrity, and dashboard
  behavior.
- **FR-013**: Only sample business input data MAY be used where needed; outputs
  MUST reflect real execution and persistence behavior.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: Aggregates are reconstructed solely from persisted
  event history; command handlers append new domain events only through the event
  store.
- **CA-002 Real Execution**: Handler and aggregate outcomes are produced by real
  replay and persistence paths; no fabricated results are allowed.
- **CA-003 Domain Enforcement**: Submission and context-first credit analysis
  rules are enforced inside aggregate/domain logic and command handling.
- **CA-004 CQRS Boundaries**: This feature introduces write-side domain logic on
  top of existing event store; projection behavior remains out of scope.
- **CA-005 Test Evidence**: Unit and integration tests prove replay correctness,
  rule enforcement, and persistence-backed command flow.
- **CA-006 Evolution Safety**: Event history remains immutable; this feature adds
  new domain behavior without rewriting historical events.
- **CA-007 Delivery Scope**: Implementation remains minimum domain slice only and
  excludes all explicitly deferred components.

### Key Entities _(include if feature involves data)_

- **LoanApplication Aggregate State**: Replayed domain state for a loan
  application lifecycle, including submission and credit-analysis-related stages.
- **AgentSession Aggregate State**: Replayed domain state for an agent-driven
  session, including context readiness and analysis completion eligibility.
- **Domain Command**: Intent to change domain state (minimum scope:
  submit application, credit analysis completed).
- **Domain Event**: Immutable fact emitted by validated aggregate transitions and
  appended to the event store.

### Assumptions

- Event Store Core from Feature 1 is available and functioning against PostgreSQL.
- Event type naming and payload shape for this slice are defined within Feature 2
  and kept minimal for interim scope.
- Integration tests have access to a real PostgreSQL environment.

## Success Criteria _(mandatory)_

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: Replaying persisted events reconstructs `LoanApplication` and
  `AgentSession` state with 100% deterministic test outcomes across repeated runs.
- **SC-002**: `handle_submit_application` appends valid domain events in 100% of
  valid test cases and rejects invalid cases without persistence side effects.
- **SC-003**: `handle_credit_analysis_completed` rejects invalid session history
  in 100% of invalid test cases and succeeds in 100% of valid-context cases.
- **SC-004**: Integration tests confirm persistence-backed command execution,
  with 100% of asserted domain events present in the real event store.
- **SC-005**: Scope audit confirms zero implementation of excluded components
  (ComplianceRecord, AuditLedger, projections, MCP, Streamlit, LangGraph,
  upcasting, integrity, dashboard) within Feature 2.
