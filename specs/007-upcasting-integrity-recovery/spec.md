# Feature Specification: Upcasting, Integrity & Gas Town Recovery

**Feature Branch**: `[007-upcasting-integrity-recovery]`  
**Created**: 2026-03-25  
**Status**: Draft  
**Input**: User description: "Upcasting, Integrity & Gas Town Recovery"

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

### User Story 1 - Safe Historical Replay via Upcasting (Priority: P1)

As a platform operator, I need historical events to load in the current expected shape so replay and decision logic stay valid without rewriting stored history.

**Why this priority**: If historical replay fails, the system cannot safely recover, verify, or continue business workflows.

**Independent Test**: Seed older-version events, load through normal read paths, and verify current-shape event data is produced while persisted raw event payloads remain unchanged.

**Acceptance Scenarios**:

1. **Given** persisted events with older versions, **When** history is loaded for replay, **Then** events are automatically upcast into the current expected shape.
2. **Given** upcasted load results, **When** persisted rows are checked directly, **Then** raw payload and version values in storage are unchanged.

---

### User Story 2 - Tamper-Evident Audit Chain Verification (Priority: P2)

As a governance stakeholder, I need integrity verification over persisted event history so any tampering is explicitly detectable and reportable.

**Why this priority**: Trustworthiness requires proof that audited history has not been silently modified.

**Independent Test**: Build an integrity chain from persisted events, verify it succeeds on original history, then alter a persisted record in a controlled test and verify tamper detection fails with explicit evidence.

**Acceptance Scenarios**:

1. **Given** persisted event history, **When** integrity chain verification runs, **Then** it produces a deterministic pass/fail result and traceable verification output.
2. **Given** modified historical content in a controlled test, **When** verification runs, **Then** it reports tampering and identifies the failing position.

---

### User Story 3 - Agent Crash Recovery from Event History (Priority: P3)

As an operations engineer, I need agent context reconstruction from persisted session events so interrupted work can resume safely without hidden in-memory assumptions.

**Why this priority**: Recovery is required for resilience and safe continuation after interruptions.

**Independent Test**: Simulate interrupted sessions with complete and partial work endings, reconstruct context from persisted events only, and verify safe continuation or explicit reconciliation requirement.

**Acceptance Scenarios**:

1. **Given** a session ending in a complete state, **When** context is reconstructed, **Then** returned context is sufficient to continue safely.
2. **Given** a session ending in unresolved intermediate state, **When** context is reconstructed, **Then** result is flagged as `NEEDS_RECONCILIATION`.

---

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- No upcaster exists for an older event version.
- Upcaster inference cannot be justified deterministically.
- Event payload contains unknown legacy values that do not map safely.
- Integrity verification is run against empty history.
- Integrity verification detects a mismatch at a middle position (not only the final position).
- Session replay history is long and requires summarized context plus retention of recent critical events.
- Session ends after a partial decision draft without final completion event.
- Session stream includes unrelated events that must not be treated as completion proof.

## Requirements _(mandatory)_

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST support automatic upcasting during event-load paths so older event versions are transformed to the current expected shape before replay/use.
- **FR-002**: System MUST keep persisted event records immutable; upcasting MUST NOT rewrite historical payloads or versions in storage.
- **FR-003**: Upcasting rules MUST be deterministic and MUST explicitly record inference decisions in the transformed event metadata or transformation result.
- **FR-004**: When deterministic inference is not justified, upcasting MUST produce `null` for uncertain fields rather than guessed values.
- **FR-005**: System MUST construct a tamper-evident audit integrity chain over persisted events using SHA-256 hashing.
- **FR-006**: Integrity verification MUST return explicit pass/fail outcomes and identify the first failing position when tampering is detected.
- **FR-007**: System MUST provide agent context reconstruction from persisted session events only, without relying on in-memory state.
- **FR-008**: Reconstructed context MUST include a summary of older history and preserve the most recent critical events needed for safe continuation.
- **FR-009**: If reconstructed session state ends in partial or unresolved decision flow, reconstruction MUST return `NEEDS_RECONCILIATION`.
- **FR-010**: Feature MUST include unit tests for upcasting and gas-town recovery behavior and persistence-backed integration tests for integrity verification behavior.
- **FR-011**: Feature scope MUST exclude MCP, Streamlit, LangGraph UI wiring, and bonus packaging work.
- **FR-012**: All outputs for upcasting, integrity, and recovery MUST be derived from real persisted history; fabricated results are prohibited.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: Specify how this feature writes and reads from the event
  store as the only source of truth.
- **CA-002 Real Execution**: Specify how outputs are produced from real execution
  and persisted events; identify any sample input data and where it is allowed.
- **CA-003 Domain Enforcement**: List aggregate invariants and command-handler
  rules that enforce domain behavior.
- **CA-004 CQRS Boundaries**: Define write-side events and read-side projections;
  confirm projections are non-authoritative.
- **CA-005 Test Evidence**: Define required tests for replay, concurrency,
  projection integrity, upcasting, and recovery.
- **CA-006 Evolution Safety**: Define event versioning/upcasting approach with no
  historical rewrite.
- **CA-007 Delivery Scope**: Confirm required deliverables are completed before
  bonus work and repository structure constraints are preserved.

- **CA-001 Event Truth**: Upcasting, integrity verification, and recovery all read from persisted event history as authoritative truth; no alternate state store is introduced.
- **CA-002 Real Execution**: Verification results and reconstructed context are generated from real event-store reads and persisted events, including integration checks.
- **CA-003 Domain Enforcement**: Recovery does not introduce new write-side decisions; unresolved states are explicitly flagged instead of silently continued.
- **CA-004 CQRS Boundaries**: Read/recovery helpers remain non-authoritative and do not mutate source history.
- **CA-005 Test Evidence**: Unit and persistence-backed integration tests cover deterministic upcasting, tamper detection, and crash-recovery behavior.
- **CA-006 Evolution Safety**: Event history is never rewritten; schema evolution occurs through load-time upcasting only.
- **CA-007 Delivery Scope**: Deliverables are limited to upcasting, integrity chain, recovery behavior, and required tests/docs.

### Key Entities _(include if feature involves data)_

- **UpcastRule**: Declares source event type/version, target version, deterministic transformation behavior, and inference notes.
- **UpcastedEventView**: Load-time transformed event representation used by current code while preserving raw persisted event rows.
- **IntegrityChainLink**: Per-position hash artifact containing prior-link dependency and event fingerprint used for tamper evidence.
- **IntegrityVerificationResult**: Verifiable output showing pass/fail status, evaluated range, and first failing position when integrity breaks.
- **ReconstructedAgentContext**: Recovery artifact for agent continuation containing session status, summarized history, critical recent events, and continuation safety flag.

### Assumptions

- Existing persisted event metadata and ordering are available for deterministic replay and integrity traversal.
- Current domain event set contains enough session lifecycle signals to determine complete vs unresolved execution endings.
- Recovery output format can evolve in future MCP-facing features, but this feature defines the authoritative recovery content.

## Success Criteria _(mandatory)_

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: 100% of supported older-version event samples load through automatic upcasting into the current expected shape without mutating persisted raw payloads.
- **SC-002**: 100% of deterministic-inference test scenarios produce stable, repeatable upcast outputs across repeated runs.
- **SC-003**: Integrity verification detects all introduced tamper scenarios in controlled tests and reports a failing position for each.
- **SC-004**: 100% of crash-recovery tests classify incomplete session endings as `NEEDS_RECONCILIATION` rather than safe-to-continue.
- **SC-005**: 100% of recovery integration tests reconstruct continuation context from persisted session history only.
