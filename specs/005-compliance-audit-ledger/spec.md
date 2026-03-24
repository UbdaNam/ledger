# Feature Specification: Compliance Record & Audit Ledger

**Feature Branch**: `[005-compliance-audit-ledger]`  
**Created**: 2026-03-24  
**Status**: Draft  
**Input**: User description: "Compliance Record & Audit Ledger"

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

### User Story 1 - Event-Sourced Compliance State (Priority: P1)

As a domain operator, I need a `ComplianceRecord` aggregate that tracks compliance
checks and readiness state from immutable events so downstream decisions use
deterministic, replayable compliance truth.

**Why this priority**: Compliance readiness is a core governance gate and must be
correct before audit linking and broader governance workflows.

**Independent Test**: Append compliance events through command flow, replay the
aggregate history, and verify lifecycle/readiness state is deterministic.

**Acceptance Scenarios**:

1. **Given** an application with initial compliance events, **When**
   `ComplianceRecord` replays history, **Then** it reconstructs compliance
   status and readiness consistently.
2. **Given** invalid lifecycle progression for compliance state, **When** a
   command tries to append violating events, **Then** aggregate/handler rules
   reject the action and no invalid state progression is persisted.

---

### User Story 2 - Traceable Audit Ledger Linkage (Priority: P2)

As an auditor, I need an `AuditLedger` aggregate that records linked actions with
causal trace context so related activity across streams is reconstructable by replay.

**Why this priority**: Production-grade auditability requires explicit, replayable
trace linkage beyond isolated stream events.

**Independent Test**: Append audit ledger events with trace metadata and replay
ledger history to verify linked action chains are preserved.

**Acceptance Scenarios**:

1. **Given** related operations across compliance and loan/session streams,
   **When** audit entries are appended, **Then** replayed ledger state preserves
   explicit trace linkage via correlation and causation context.
2. **Given** an attempted audit entry without required context linkage,
   **When** command/aggregate rules evaluate the action, **Then** orphaned entry
   creation is rejected.

---

### User Story 3 - Real Persistence and Handler Integrity (Priority: P3)

As a maintainer, I need compliance and audit command flows to append through the
real event store path and replay correctly so governance behavior remains truthful
and operationally reliable.

**Why this priority**: This verifies production-grade integrity and prevents
documentation-only or simulated governance behavior.

**Independent Test**: Execute integration flows against real PostgreSQL-backed
EventStore and verify persisted events plus replayed aggregate state.

**Acceptance Scenarios**:

1. **Given** compliance and audit commands, **When** handlers process them,
   **Then** events are persisted through real EventStore append paths and replay
   reconstructs expected states.
2. **Given** current foundation boundaries, **When** this feature is delivered,
   **Then** deferred infrastructure (projections, MCP, dashboard, orchestration)
   remains unimplemented.

---

### Edge Cases

- Compliance check outcomes conflict across events for the same application.
- Audit entry attempts reference missing or empty correlation/causation context.
- Replay order includes mixed event types and must remain deterministic.
- Command flows attempt to write compliance/audit entries after terminal states.
- Cross-stream linkage exists but one stream contains no corresponding context event.
- Legacy historical events lacking newer linkage fields remain replay-safe.

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001**: System MUST provide a replayable `ComplianceRecord` aggregate that
  tracks compliance lifecycle status, check outcomes, and readiness state for an
  application.
- **FR-002**: System MUST provide a replayable `AuditLedger` aggregate that records
  linked audit actions with explicit traceability context.
- **FR-003**: Compliance and audit command flows MUST append events through the real
  EventStore path and preserve event-store truth as the sole authority.
- **FR-004**: Compliance lifecycle rules MUST reject invalid state transitions and
  prevent readiness progression without required check outcomes.
- **FR-005**: Audit ledger rules MUST reject orphaned entries that lack required
  context linkage for traceability.
- **FR-006**: Audit linkage MUST preserve and expose correlation/causation chains
  across related actions through deterministic replayed history.
- **FR-007**: Handlers MUST maintain current aggregate boundaries and avoid moving
  business rules into non-domain layers.
- **FR-008**: Unit tests MUST verify replay determinism and lifecycle guard behavior
  for `ComplianceRecord` and `AuditLedger`.
- **FR-009**: Integration tests MUST verify persisted compliance/audit events and
  replayed state correctness against real PostgreSQL-backed EventStore execution.
- **FR-010**: Feature MUST remain scope-disciplined and MUST NOT implement
  projections, MCP, Streamlit, LangGraph, upcasting, integrity logic, or other
  deferred infrastructure.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: Compliance and audit state are reconstructed from
  persisted event history through aggregate replay.
- **CA-002 Real Execution**: Acceptance evidence is produced from real execution
  and persisted events only; no fabricated audit/compliance outcomes are allowed.
- **CA-003 Domain Enforcement**: Compliance readiness and audit-linkage invariants
  are enforced in aggregates/handlers.
- **CA-004 CQRS Boundaries**: Feature introduces no projection authority and keeps
  read-optimization infrastructure out of this scope.
- **CA-005 Test Evidence**: Required tests cover replay determinism, lifecycle
  guards, linkage integrity, and real persistence-backed handler behavior.
- **CA-006 Evolution Safety**: Feature preserves immutable event history and
  backward-safe replay behavior.
- **CA-007 Delivery Scope**: Deliverables stay within core domain hardening for
  compliance and audit aggregates only.

### Key Entities _(include if feature involves data)_

- **ComplianceRecord**: Event-sourced compliance aggregate for an application,
  containing compliance status, check outcomes, and decision-readiness state.
- **AuditLedger**: Event-sourced audit aggregate storing linked audit entries with
  correlation/causation context for cross-stream traceability.
- **ComplianceCheckOutcome**: Domain object representing one compliance rule/check
  result and its effect on readiness progression.
- **AuditLinkChain**: Replay-derived linked action chain that ties related events
  across streams through trace metadata.

### Assumptions

- Existing event store schema and append/load behavior remain the persistence base.
- Existing metadata hardening (`correlation_id`, `causation_id`) is available and
  reused for compliance/audit linkage.
- Later-scope infrastructure (projections, MCP, dashboards) will consume these
  aggregates in future features and is not implemented here.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: 100% of tested compliance command flows replay into deterministic
  `ComplianceRecord` state with correct readiness outcomes.
- **SC-002**: 100% of tested audit command flows replay into deterministic
  `AuditLedger` linkage state with preserved correlation/causation chains.
- **SC-003**: 100% of invalid compliance lifecycle or orphan-audit scenarios in
  defined tests are rejected before invalid persistence.
- **SC-004**: Real PostgreSQL-backed integration tests confirm persisted
  compliance/audit events and replayed state correctness for all primary flows.
- **SC-005**: No deferred-scope infrastructure components are introduced while
  delivering this feature.
