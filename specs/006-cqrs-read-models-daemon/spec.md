# Feature Specification: CQRS Read Models & Projection Daemon

**Feature Branch**: `[006-cqrs-read-models-daemon]`  
**Created**: 2026-03-24  
**Status**: Draft  
**Input**: User description: "CQRS Read Models & Projection Daemon"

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

### User Story 1 - Read Models Built from Event History (Priority: P1)

As an operator, I need projection-backed read models that are rebuilt from persisted
events so read queries can return current, reproducible business views without
compromising event-store truth.

**Why this priority**: This is the core CQRS capability that unlocks practical read
use cases while preserving event sourcing correctness.

**Independent Test**: Persist representative write-side events, run projection build,
and verify read models match replayed outcomes from event history only.

**Acceptance Scenarios**:

1. **Given** persisted events for loan, session, compliance, and audit streams,
   **When** projections are built from global event history, **Then** read models
   expose current application summary, agent performance, and compliance/audit views.
2. **Given** existing read-model rows,
   **When** a full rebuild is executed from event history,
   **Then** resulting read-model state is reproducible and consistent.

---

### User Story 2 - Ordered Projection Daemon with Checkpointing (Priority: P2)

As a platform maintainer, I need a projection daemon that consumes persisted events
in global order with checkpoint tracking so projection updates are reliable and
operationally safe.

**Why this priority**: Ordered consumption and checkpoint safety prevent duplicate
or skipped event ranges, which is essential for trustworthy read models.

**Independent Test**: Run daemon across multiple batches, restart from checkpoint,
and verify no missed or duplicated range processing.

**Acceptance Scenarios**:

1. **Given** a checkpoint at position N, **When** the daemon resumes,
   **Then** it processes events strictly after N in global order.
2. **Given** daemon interruption during processing,
   **When** daemon restarts,
   **Then** checkpoint behavior prevents accidental skipped ranges and duplicated outcomes.

---

### User Story 3 - Measurable Lag and Operational Readiness (Priority: P3)

As an enterprise reader of system status, I need projection lag to be measurable
and explicitly treated as a read concern so write correctness remains isolated from
read-side delay.

**Why this priority**: This enables production operations and future MCP/dashboard
layers without violating source-of-truth boundaries.

**Independent Test**: Introduce a controlled event backlog, run projection updates,
and verify lag metrics/reporting and documented read-side behavior.

**Acceptance Scenarios**:

1. **Given** new write-side events not yet projected,
   **When** lag is inspected,
   **Then** lag is measurable and visible as a read-side delay.
2. **Given** stale projections,
   **When** write-side commands execute,
   **Then** write-side correctness remains unaffected by read lag.

---

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- Projection daemon starts with no checkpoint state.
- Checkpoint references a position ahead of available events.
- Event backlog requires multiple processing batches.
- Projection run is interrupted mid-batch and must resume safely.
- Projection rows already exist and rebuild is requested.
- Unknown or deferred event types appear in stream and must not corrupt read models.
- Read side lags behind writes while write path continues normally.

## Requirements _(mandatory)_

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST provide a projection daemon that consumes persisted events
  in global order and updates read models incrementally.
- **FR-002**: System MUST track projection checkpoints so daemon restarts continue
  from the correct global position.
- **FR-003**: System MUST provide an `ApplicationSummary` read model representing
  current application-oriented state derived from persisted events.
- **FR-004**: System MUST provide an `AgentPerformance` read model representing
  aggregated execution/performance metrics derived from persisted events.
- **FR-005**: System MUST provide a `ComplianceAudit` read model supporting
  compliance/audit-focused historical review derived from persisted events.
- **FR-006**: System MUST support projection rebuild from history so read-model
  state can be re-created from persisted events.
- **FR-007**: System MUST treat projection lag as an expected CQRS tradeoff and
  MUST expose measurable lag information.
- **FR-008**: Projection processing MUST avoid accidental duplication and skipped
  ranges through checkpoint-safe behavior.
- **FR-009**: Read-side projection correctness MUST NOT affect write-side command
  correctness or event-store truth.
- **FR-010**: Feature MUST include unit and real PostgreSQL-backed integration
  tests for projection behavior, checkpointing, rebuilds, and lag handling.
- **FR-011**: Feature MUST remain scope-disciplined and MUST NOT implement MCP,
  Streamlit, LangGraph, upcasting, or integrity subsystem logic.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: Projection read models are derived from persisted event
  history and are explicitly non-authoritative.
- **CA-002 Real Execution**: Acceptance evidence comes from real daemon/projection
  execution against persisted events, including PostgreSQL-backed integration tests.
- **CA-003 Domain Enforcement**: Business decisions remain on write side;
  projections only materialize read state and metrics.
- **CA-004 CQRS Boundaries**: Write model remains source of truth; read model is
  optimized and lag-tolerant.
- **CA-005 Test Evidence**: Tests cover projection replay/build, checkpoint safety,
  rebuild behavior, lag handling, and restart recovery.
- **CA-006 Evolution Safety**: Projection design remains history-preserving and
  replay-safe without rewriting historical events.
- **CA-007 Delivery Scope**: Deliverables are limited to read models, daemon,
  schema additions, and required tests/documentation.

### Key Entities _(include if feature involves data)_

- **ProjectionCheckpoint**: Tracks the most recent processed global event position
  and processing timestamps for daemon resume safety.
- **ApplicationSummary**: Materialized read view of current application-centric
  lifecycle and decision context for query use cases.
- **AgentPerformance**: Materialized read view of agent/session performance and
  execution aggregates for operational analysis.
- **ComplianceAuditView**: Materialized read view of compliance readiness and
  audit linkage history for review and oversight.

### Assumptions

- Existing event-store persistence and global ordering remain available.
- Existing write-side events (loan/session/compliance/audit) are sufficient to
  derive required read-side models for this feature.
- Later MCP/dashboard features will consume these projections but are not part
  of this scope.

## Success Criteria _(mandatory)_

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: 100% of primary projection integration tests confirm read models are
  built and updated from persisted events in the real event store.
- **SC-002**: 100% of checkpoint tests verify restart behavior processes neither
  skipped nor duplicated event ranges.
- **SC-003**: 100% of rebuild tests confirm projection state can be reproduced
  from historical events.
- **SC-004**: Lag reporting is available in all daemon runs and demonstrates
  measurable pending-event distance during controlled backlog scenarios.
- **SC-005**: Write-side test outcomes remain unchanged while projections are
  introduced, confirming read-side isolation from source-of-truth correctness.
