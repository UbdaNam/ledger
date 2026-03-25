# Feature Specification: Streamlit Playground Dashboard

**Feature Branch**: `009-streamlit-playground-dashboard`  
**Created**: 2026-03-25  
**Status**: Draft  
**Input**: User description: "Streamlit Playground Dashboard"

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

### User Story 1 - Run and control real workflow (Priority: P1)

A presenter can initialize a sample application, start workflow execution, and trigger restart/resume actions from a single control panel, with all actions executed through the real backend.

**Why this priority**: Demonstration control is the minimum viable value for reviewer walkthroughs and must prove real execution.

**Independent Test**: Can be fully tested by running a new sample flow and a resume-capable flow from the dashboard, then confirming persisted backend state changes.

**Acceptance Scenarios**:

1. **Given** no active demo flow, **When** the presenter initializes a sample application, **Then** a new persisted application appears and becomes visible in dashboard status views.
2. **Given** a persisted flow with supported restart/resume state, **When** the presenter triggers restart or resume, **Then** the action executes through real backend paths and updated persisted state is shown.

---

### User Story 2 - Observe live ledger and domain views (Priority: P2)

A presenter can monitor near-real-time event feed, application status, compliance/audit read views, and agent/session progress from persisted system state.

**Why this priority**: Read visibility proves that dashboard output reflects authoritative history and current projections.

**Independent Test**: Can be fully tested by running one workflow, refreshing/auto-refreshing the dashboard, and verifying each panel reflects persisted values.

**Acceptance Scenarios**:

1. **Given** workflow events are being produced, **When** the event feed panel updates, **Then** newly persisted events become visible in order without fabricated entries.
2. **Given** application, compliance, audit, and agent-session data exist, **When** the presenter opens related panels, **Then** each panel shows backend-backed values consistent with persisted state.

---

### User Story 3 - Demonstrate health, integrity, and recovery status (Priority: P3)

A presenter can inspect system health/integrity/recovery indicators from real data to explain platform readiness and failure-handling behavior.

**Why this priority**: This supports trust and auditability during final presentation and reviewer Q&A.

**Independent Test**: Can be fully tested by loading health/integrity/recovery panel data for active and completed flows and confirming values are backend-derived.

**Acceptance Scenarios**:

1. **Given** persisted ledger history exists, **When** health/integrity view is loaded, **Then** integrity and lag indicators are shown from real backend outputs.
2. **Given** resumable or recovered session history exists, **When** recovery panel is viewed, **Then** restart/resume-related status is shown from persisted recovery data.

---

### Edge Cases

- What happens when the dashboard cannot reach the backend temporarily during refresh?
- What happens when no applications or sessions exist yet?
- How does the system handle a restart/resume request for a flow that is not resumable?
- How does the event feed behave when high event volume exceeds one refresh window?
- How are stale projections communicated when write-side state is newer than read-side snapshots?
- How are integrity or recovery check failures surfaced without masking actionable details?

## Requirements _(mandatory)_

### Functional Requirements

- **FR-001**: System MUST provide a presentation-layer dashboard for interacting with the existing Ledger backend.
- **FR-002**: System MUST present a control panel that can initialize a sample application using real command-side backend execution.
- **FR-003**: System MUST allow running the real agentic workflow path available in the backend.
- **FR-004**: System MUST expose restart/resume actions only where supported by current backend capabilities.
- **FR-005**: System MUST present a near-real-time event feed backed by persisted event history.
- **FR-006**: System MUST present aggregate/application status using backend-backed read views.
- **FR-007**: System MUST present compliance and audit views backed by persisted backend data.
- **FR-008**: System MUST present agent/session progress and state from persisted backend data.
- **FR-009**: System MUST present health, integrity, and recovery information where supported by existing backend outputs.
- **FR-010**: System MUST make refresh behavior explicit so users understand update cadence and data recency.
- **FR-011**: System MUST clearly identify when displayed data may be projection-lagged versus event-truth fresh.
- **FR-012**: System MUST not fabricate workflow progress, outcomes, event feed entries, or read-model values.
- **FR-013**: System MUST not duplicate or re-implement domain business rules in the UI layer.
- **FR-014**: System MUST ensure all meaningful actions are routed through real backend interfaces (MCP wrappers or thin shared service calls).
- **FR-015**: System MUST handle backend and validation errors with user-visible, actionable feedback without hiding failure state.
- **FR-016**: System MUST preserve scope discipline by excluding bonus what-if/regulatory packaging work.
- **FR-017**: System MUST provide a stable presenter walkthrough path across control, feed, status, compliance/audit, agent/session, and health/integrity/recovery panels.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: All dashboard actions and displays MUST resolve to persisted event-store and projection-backed state; dashboard memory is non-authoritative.
- **CA-002 Real Execution**: Demo actions MUST invoke real backend execution paths; sample application initialization is allowed as input seeding, not as simulated output.
- **CA-003 Domain Enforcement**: Domain invariants remain enforced by aggregates and command handlers; dashboard only passes inputs and renders results.
- **CA-004 CQRS Boundaries**: Write actions MUST use command-side interfaces, while status/feed/read views MUST use query-side views and documented stream exceptions.
- **CA-005 Test Evidence**: Feature acceptance MUST include UI-path verification that actions create real persisted changes and that feed/read panels reflect those changes.
- **CA-006 Evolution Safety**: Feature MUST consume existing event evolution behavior without rewriting historical events.
- **CA-007 Delivery Scope**: Deliverables are limited to dashboard presentation and minimal supporting modules; no bonus packaging or unrelated platform expansion.

### Key Entities _(include if feature involves data)_

- **Dashboard Run Context**: Presenter-selected workflow context including selected application/session identifiers and last refresh timestamp.
- **Control Action Request**: User-initiated action intent (initialize, run, restart, resume, integrity check) sent to real backend execution paths.
- **Event Feed Item**: Ordered persisted event fact with identity, stream context, type, payload summary, and recorded time.
- **Application Status View**: Backend-derived application lifecycle and compliance readiness snapshot.
- **Compliance Audit View**: Backend-derived compliance and audit linkage snapshot used for governance demonstration.
- **Agent Session View**: Backend-derived agent/session progress and recovery-related status.
- **Ledger Health View**: Backend-derived integrity and projection-lag indicators for operational confidence.

### Assumptions

- The existing backend already exposes command and read paths required for initialize, run, restart/resume (where supported), integrity, and recovery views.
- A near-real-time experience is satisfied by explicit periodic refresh and manual refresh controls.
- Demo users operate in a trusted internal environment; authentication/authorization changes are out of scope for this feature.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: A presenter can initialize and start a sample workflow from the dashboard in under 3 minutes during a walkthrough.
- **SC-002**: At least 95% of dashboard-triggered control actions produce visible persisted-state updates in dashboard views within the declared refresh window.
- **SC-003**: Event feed updates show newly persisted events in correct order on each refresh cycle with zero fabricated entries in acceptance validation.
- **SC-004**: All required panels (control, event feed, application status, compliance/audit, agent/session, health/integrity/recovery) are demonstrable in one continuous session without leaving the dashboard.
- **SC-005**: Restart/resume interactions, when supported by backend state, succeed and show backend-derived recovery status in at least one end-to-end demo scenario.
- **SC-006**: Reviewers can verify from dashboard output that all displayed workflow outcomes map to real persisted backend state for sampled scenarios.
