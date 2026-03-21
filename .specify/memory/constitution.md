<!--
Sync Impact Report
- Version change: template -> 1.0.0
- Modified principles:
	- Placeholder Principle 1 -> I. Event-Sourced Truth First
	- Placeholder Principle 2 -> II. No Fake Execution
	- Placeholder Principle 3 -> III. Domain Rules Live in Domain Logic
	- Placeholder Principle 4 -> IV. Required Structure and Submission Fidelity
	- Placeholder Principle 5 -> V. CQRS and Projection Discipline
	- Added: VI. Real Testing Over Simulated Confidence
	- Added: VII. Presentable but Honest Delivery
	- Added: VIII. Evolution Without History Loss
- Added sections:
	- Implementation Constraints & Architecture Boundaries
	- Delivery Workflow & Quality Gates
- Removed sections:
	- Placeholder-only template sections and comments
- Templates requiring updates:
	- ✅ updated: .specify/templates/plan-template.md
	- ✅ updated: .specify/templates/spec-template.md
	- ✅ updated: .specify/templates/tasks-template.md
	- ⚠ pending/not present: .specify/templates/commands/*.md (directory not found)
	- ✅ updated: README.md
- Follow-up TODOs:
	- None
-->

# Ledger Constitution

## Core Principles

### I. Event-Sourced Truth First

The event store is the single source of truth for business state. All current state
MUST be derived from immutable event history, and no feature MAY introduce an
alternative authoritative data path that bypasses event persistence. Rationale:
auditability and replay depend on one canonical, immutable history.

### II. No Fake Execution

The system MUST NOT fabricate workflow execution, agent decisions, projections,
audit trails, or recovery outcomes. Sample input data MAY be used only for
initialization, demos, and tests. All meaningful outputs MUST come from actual
runtime behavior and persisted events. Rationale: trust requires that observed
results are reproducible from real execution history.

### III. Domain Rules Live in Domain Logic

Business rules MUST be enforced in aggregates and command handlers, not UI,
transport, or orchestration glue. Command handlers MUST load aggregates from event
history, validate invariants, emit domain events, and append atomically. Interfaces
MUST NOT silently mutate business state. Rationale: rule centralization prevents
inconsistent behavior across channels and preserves integrity under concurrency.

### IV. CQRS and Projection Discipline

Write-side behavior MUST append domain events. Read-side behavior SHOULD use
projections for query performance and clarity. Projections are read models only and
MUST NOT become sources of truth. Historical or audit-focused reads MAY use direct
event history when justified in the specification. Rationale: CQRS separation keeps
writes correct while enabling fit-for-purpose read models.

### V. Real Testing Over Simulated Confidence

Claims about concurrency safety, replay correctness, projection behavior, upcasting,
integrity, and recovery MUST be verified with real tests against the actual event
store and execution paths. Tests MUST NOT mock away critical correctness guarantees
of event persistence and replay. Test suites SHOULD prefer deterministic execution
and explicit acceptance checks. Rationale: correctness claims are only credible when
validated under real system conditions.

### VI. Presentable but Honest Delivery

The implementation MUST be demo-ready, understandable, and architecturally clear.
Streamlit is a presentation layer only. LangGraph is orchestration only and MUST
NOT become a source of business truth. Documentation MUST clearly distinguish sample
input data from system-produced behavior. Rationale: presentation quality is useful
only when it does not compromise architectural truth.

### VII. Evolution Without History Loss

Event history is immutable and MUST NOT be rewritten. Schema evolution MUST occur
through explicit event versioning and upcasting on read. Historical records and
audit chains MUST preserve integrity to maintain trust over time. Rationale:
long-lived enterprise audit systems require stable, verifiable historical facts.

## Implementation Constraints & Architecture Boundaries

- The primary architecture is event-sourced CQRS for a multi-agent enterprise loan
  decision workflow.
- Every state-changing feature MUST define commands, aggregate invariants, emitted
  events, and projection update behavior.
- Any temporary cache, materialized view, or UI state MUST be explicitly marked as
  non-authoritative.
- Recovery and replay paths MUST operate from persisted event history and produce
  consistent derived state.
- Audit artifacts MUST be traceable to event IDs, causation/correlation metadata,
  and deterministic replay where applicable.

## Delivery Workflow & Quality Gates

- Every feature specification and implementation plan MUST include a constitution
  check mapped to each core principle.
- When tradeoffs appear, teams MUST prefer correctness, traceability, and
  replayability over implementation convenience.
- Delivery MUST proceed feature by feature, where each increment is real,
  testable, and demoable from persisted events.
- Bonus functionality MUST NOT interfere with required deliverables, required MCP
  interfaces, or required core components.
- A feature is not complete until tests and documentation demonstrate compliance
  with event truth, replay integrity, and audit traceability constraints.

## Governance

This constitution overrides conflicting local conventions for architecture,
specification, planning, and delivery.

- **Amendment Process**: Amendments MUST include (1) proposed text changes,
  (2) rationale, (3) impact analysis on templates and active specs, and (4)
  migration tasks for affected work. Approval requires project maintainer sign-off.
- **Versioning Policy**: Constitution versions follow semantic versioning.
  - **MAJOR**: incompatible principle removal/redefinition or governance model change.
  - **MINOR**: new principle/section or materially expanded mandatory guidance.
  - **PATCH**: wording clarifications, typo fixes, and non-semantic refinements.
- **Compliance Reviews**: Every plan review and pull request MUST verify explicit
  compliance with all core principles and fail if any non-justified violation
  exists. Any approved exception MUST be time-bounded and documented.

**Version**: 1.0.0 | **Ratified**: 2026-03-17 | **Last Amended**: 2026-03-17
