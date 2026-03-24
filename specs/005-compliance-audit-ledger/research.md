# Phase 0 Research — Compliance Record & Audit Ledger

## Decision 1: Add dedicated write-side aggregates for compliance and audit

- Decision: Introduce two new aggregates, `ComplianceRecord` and `AuditLedger`, each with isolated invariants and replay logic.
- Rationale: Keeps domain boundaries explicit, avoids overloading existing aggregates, and preserves deterministic replay semantics.
- Alternatives considered:
  - Extend `LoanApplication` to hold compliance/audit state (rejected: conflates responsibilities, weakens domain clarity).
  - Keep compliance/audit as handler-only stateless logic (rejected: weak invariant enforcement and replayability).

## Decision 2: Expand domain event catalog with additive compliance/audit event types

- Decision: Add explicit event constants for compliance and audit flows; do not modify historical semantics of existing events.
- Rationale: Event-sourced history must remain append-only and evolution-friendly.
- Alternatives considered:
  - Reuse generic existing event names (rejected: ambiguous intent and weaker governance traceability).
  - Rewrite legacy event names for uniformity (rejected: violates history-preserving principle).

## Decision 3: Reuse hardened trace metadata (`correlation_id`, `causation_id`) for audit linkage

- Decision: Require handlers to propagate normalized trace metadata for all new compliance/audit events.
- Rationale: Existing metadata infrastructure from Feature 3.1 already supports causal chain analysis and should be leveraged consistently.
- Alternatives considered:
  - Add a parallel custom linkage mechanism in payloads only (rejected: duplicates semantics and reduces consistency).
  - Store links in external read model first (rejected: deferred scope and not source-of-truth).

## Decision 4: Keep orchestration in handlers and invariants in aggregates

- Decision: Handler pattern remains load → replay → decide → append, while invariants live in aggregate methods.
- Rationale: Aligns with existing architecture and keeps business rules testable and deterministic.
- Alternatives considered:
  - Embed domain checks directly in handlers only (rejected: weak encapsulation and replay drift risk).
  - Move checks to database constraints/triggers (rejected: business semantics should remain in domain layer).

## Decision 5: Validate with real PostgreSQL integration tests

- Decision: Add integration tests that persist and reload real compliance/audit events through EventStore.
- Rationale: Constitution requires real execution evidence and honest persistence-based verification.
- Alternatives considered:
  - Unit-only validation with mocked EventStore (rejected: insufficient evidence for persistence correctness).
  - Snapshot-style synthetic proofs (rejected: not trustworthy as authoritative proof).

## Decision 6: Explicitly defer projections/MCP/dashboard/upcasting/integrity

- Decision: Document future compatibility points but implement none of these in Feature 4.
- Rationale: Maintains scope discipline and avoids partial infrastructure that could distract from write-side correctness.
- Alternatives considered:
  - Build minimal projection now “for convenience” (rejected: scope creep).
  - Add upcasting hooks preemptively (rejected: premature and not required by current feature).

## Resolved Clarifications

All previously unknown items in technical context are resolved:

- Language/runtime: Python 3.12+
- Storage/testing: real PostgreSQL via existing EventStore + pytest integration
- Integration pattern: extend current aggregate/handler architecture without introducing new platform layers
- Scope boundaries: explicitly preserved and documented

## Phase 1 Review Findings (Implemented)

- Metadata normalization review confirmed event metadata is normalized in
  `src/models/events.py` and persisted through `src/event_store.py` append paths.
- Handler orchestration review confirmed existing write path remains
  load → replay → decide → append and is now mirrored for compliance/audit flows
  in `src/commands/handlers.py`.
- Aggregate interaction review confirmed compliance and audit aggregates remain
  write-side invariant owners while handlers stay orchestration-focused.
- Supporting definitions were added in `src/models/domain_event_types.py`,
  typed payload models in `src/models/events.py`, and reusable fixture builders in
  `tests/fixtures/domain_events.py`.

## Scope Safety Verification (Post-Implementation)

Checked `src/` and `tests/` after implementation and confirmed **not introduced**:

- projections/read-model infrastructure
- MCP integration
- Streamlit/dashboard code
- LangGraph/orchestration expansion
- upcasting pipeline implementation
- integrity subsystem work

Feature delivery remains strictly focused on write-side governance and traceability.
