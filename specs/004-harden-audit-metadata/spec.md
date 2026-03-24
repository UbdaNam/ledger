# Feature Specification: Foundation Hardening & Audit Metadata

**Feature Branch**: `[004-harden-audit-metadata]`  
**Created**: 2026-03-22  
**Status**: Draft  
**Input**: User description: "Foundation Hardening & Audit Metadata"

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

### User Story 1 - Traceable Event Metadata (Priority: P1)

As a reviewer and operator, I need all newly appended domain events to carry
consistent correlation and causation metadata so I can trace related decisions
across command flows without ambiguity.

**Why this priority**: Metadata traceability is foundational for auditability and
incident analysis; without it, downstream governance evidence is weak.

**Independent Test**: Execute command flows that append events and verify persisted
events include valid correlation and causation metadata for each write.

**Acceptance Scenarios**:

1. **Given** a command flow that appends one or more events, **When** events are
   persisted, **Then** each persisted event includes consistent `correlation_id`
   and `causation_id` metadata values.
2. **Given** a dual-stream command flow, **When** events are appended atomically,
   **Then** both streams contain traceable metadata that ties those events to the
   same operation context.

---

### User Story 2 - Guarded Session Model Versioning (Priority: P2)

As a domain maintainer, I need `AgentSession` to track explicit model-version
context and reject ambiguous completion flows so domain decisions remain valid
as assumptions evolve.

**Why this priority**: Session-level model assumptions directly affect correctness
of completion decisions and must be explicit to avoid silent drift.

**Independent Test**: Run session lifecycle tests that establish context with model
version data, then verify valid/invalid completion paths based on version guards.

**Acceptance Scenarios**:

1. **Given** a session with context established using a model version, **When**
   completion is attempted with compatible assumptions, **Then** the flow succeeds.
2. **Given** a session with missing or conflicting model-version assumptions,
   **When** completion is attempted, **Then** the flow is rejected with a domain
   error and no invalid state progression.

---

### User Story 3 - Concurrency Loser Re-evaluation Clarity (Priority: P3)

As a developer, I need optimistic concurrency loser behavior to be explicitly
documented and tested as reload → replay → re-evaluate so retry handling is safe
and does not perform blind re-submission.

**Why this priority**: This hardens correctness under contention and prevents
unsafe automatic retries that could violate domain assumptions.

**Independent Test**: Run concurrency-focused tests that force one winner and one
loser, then verify loser-side handling follows re-evaluation against fresh state.

**Acceptance Scenarios**:

1. **Given** concurrent operations on the same expected version, **When** one
   operation loses optimistic concurrency, **Then** loser handling requires fresh
   reload/replay before any follow-up decision.
2. **Given** loser-side re-evaluation finds updated state invalidates the action,
   **When** processing continues, **Then** no blind retry append occurs.

---

### Edge Cases

- Missing metadata fields in command context at append time.
- Metadata present but malformed (empty, non-traceable, or inconsistent across
  events created in one operation).
- Session completion attempted before context/model version is established.
- Session completion attempted with conflicting model-version assumptions.
- Concurrency loser path tries to append without fresh replay.
- Aggregate lifecycle state transitions attempted from invalid intermediate state.

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001**: System MUST persist `correlation_id` and `causation_id` metadata for
  all newly appended domain events.
- **FR-002**: System MUST ensure metadata propagation is consistent for single-stream
  and cross-stream append operations within the same command flow.
- **FR-003**: System MUST enforce that command handlers pass tracing metadata through
  the real event-store append path rather than bypassing persistence behavior.
- **FR-004**: System MUST track session model-version context explicitly when session
  context is established.
- **FR-005**: System MUST reject ambiguous or invalid session completion flows when
  model-version assumptions are absent, conflicting, or incompatible.
- **FR-006**: System MUST make aggregate lifecycle and state progression rules more
  explicit and readable while keeping current interim scope boundaries.
- **FR-007**: System MUST document optimistic concurrency loser handling as
  reload → replay → re-evaluate (not blind retry).
- **FR-008**: System MUST include tests proving metadata persistence/traceability,
  model-version guard enforcement, and loser-side re-evaluation behavior.
- **FR-009**: System MUST preserve event store authority as the sole source of truth
  for write-side correctness.
- **FR-010**: System MUST NOT implement deferred out-of-scope capabilities
  (ComplianceRecord, AuditLedger, projections/read-model expansion, MCP, Streamlit,
  LangGraph, upcasting pipeline, integrity subsystem).

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: All hardening changes must continue to append/read through
  the event store, with persisted events as authoritative truth.
- **CA-002 Real Execution**: Acceptance evidence must come from real test runs and
  persisted outcomes; no fabricated metadata, retries, or outputs are allowed.
- **CA-003 Domain Enforcement**: Aggregate and handler rules must enforce lifecycle,
  model-version guards, and re-evaluation semantics under contention.
- **CA-004 CQRS Boundaries**: Write-side correctness must remain event-history based;
  no projection authority is introduced.
- **CA-005 Test Evidence**: Tests must explicitly demonstrate metadata traceability,
  guard enforcement, and loser-path re-evaluation behavior.
- **CA-006 Evolution Safety**: Hardening must remain compatible with current event
  history and avoid historical rewrite.
- **CA-007 Delivery Scope**: Deliverables remain limited to foundation hardening and
  related tests/docs only.

### Key Entities _(include if feature involves data)_

- **EventTraceMetadata**: Per-event trace context containing `correlation_id` and
  `causation_id` that links related events and causal chains.
- **SessionModelContext**: Session-level context that records model-version
  assumptions used to validate completion decisions.
- **AggregateLifecycleState**: Explicit, replay-derived state markers for current
  aggregates that define valid transition boundaries.
- **ConcurrencyReevaluationRecord**: Evidence artifact from loser-side handling
  showing reload/replay/re-evaluate before any further action.

### Assumptions

- Existing write flows and aggregate boundaries remain the baseline; this feature
  strengthens them without introducing new major domain components.
- Trace metadata values are provided by calling command flows and must be preserved
  consistently through persistence.
- Existing deferred scope remains intentionally out of implementation for this pass.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: 100% of events produced by hardened command flows include both
  correlation and causation metadata fields in persisted history.
- **SC-002**: 100% of invalid session completion attempts with missing/conflicting
  model-version assumptions are rejected before state advancement.
- **SC-003**: Concurrency tests consistently show one winner and one loser under
  same-version contention, and loser behavior follows reload/replay/re-evaluate.
- **SC-004**: Aggregate lifecycle transition tests clearly validate allowed vs
  rejected state transitions with no scope expansion into deferred components.
- **SC-005**: Feature documentation and tests remain fully aligned with interim
  scope and constitution constraints, with no fabricated evidence.
