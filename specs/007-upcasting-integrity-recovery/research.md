# Phase 0 Research — Upcasting, Integrity & Gas Town Recovery

## Decision 1: Apply upcasting at EventStore load boundaries

- Decision: Upcasting is executed in `EventStore.load_stream()` and `EventStore.load_all()` before returning `StoredEvent` objects to callers.
- Rationale: Centralized read-path transformation ensures replay/recovery code gets consistent current-shape events without duplicating upcasting logic.
- Alternatives considered:
  - Aggregate-local upcasting (rejected: duplicated and inconsistent behavior risk).
  - Background rewrite migration of stored events (rejected: violates immutable-history requirement).

## Decision 2: Use explicit stepwise registry keyed by `(event_type, from_version)`

- Decision: `UpcasterRegistry` stores deterministic transition functions and applies them step-by-step to target versions.
- Rationale: Stepwise transitions are auditable, composable, and safer for long-lived schema evolution.
- Alternatives considered:
  - One-shot direct v1->vN converters only (rejected: brittle and hard to maintain over multiple versions).
  - Reflection/magic-based schema coercion (rejected: non-explicit inference and weak auditability).

## Decision 3: Conservative inference policy with null-default for uncertain fields

- Decision: Upcasters infer only when value is deterministically derivable; otherwise set `null` and append explicit inference notes.
- Rationale: Prevents fabricated historical semantics and preserves trust in reconstructed meaning.
- Alternatives considered:
  - Best-effort guesses from heuristics (rejected: non-deterministic and misleading).
  - Hard-fail on every missing new field (rejected: reduces resilience for valid partial legacy data).

## Decision 4: SHA-256 chained integrity links over canonical persisted event fingerprint

- Decision: Build `link_hash = SHA256(prev_hash + event_fingerprint)` in global event order using canonical serialized event fields.
- Rationale: Produces deterministic tamper-evident evidence with simple verification semantics.
- Alternatives considered:
  - Per-row independent hashes only (rejected: weaker tamper localization and chain guarantees).
  - Non-cryptographic checksums (rejected: insufficient tamper-resistance confidence).

## Decision 5: Integrity verification returns explicit first failure location

- Decision: Verification returns pass/fail plus `first_failing_global_position` and expected/actual hash details.
- Rationale: Enables actionable recovery and incident triage.
- Alternatives considered:
  - Boolean-only result (rejected: poor diagnosability).

## Decision 6: Gas Town recovery from persisted session stream only

- Decision: `reconstruct_agent_context()` loads `agent-session:{session_id}` history from event store only, summarizes older history, preserves critical recent events, and classifies continuation safety.
- Rationale: Satisfies event-truth requirements and avoids hidden in-memory dependencies after crash.
- Alternatives considered:
  - Recovery from runtime cache snapshots (rejected: not authoritative and may be stale/lost).
  - Projection-driven recovery source (rejected: projections are non-authoritative).

## Decision 7: Partial-state safety classification is explicit and strict

- Decision: If session history ends in unresolved intermediate state (e.g., context loaded but completion missing), return `NEEDS_RECONCILIATION`.
- Rationale: Prevents unsafe continuation based on incomplete evidence.
- Alternatives considered:
  - Assume continuation-ready when latest event is non-error (rejected: can hide partial work).

## Resolved Clarifications

All planning unknowns resolved:

- Upcasting integration point: EventStore read path
- Initial versioned events to upcast: agent/session + selected loan completion events
- Inference strategy: deterministic only, null otherwise
- Integrity proof model: chained SHA-256 over canonical persisted event fingerprints
- Recovery source: persisted event store only
- Partial-state behavior: explicit `NEEDS_RECONCILIATION`
- Scope discipline: MCP/Streamlit/LangGraph/bonus packaging deferred

## Baseline file-review notes

### src/models/events.py

- Stored event model supports versioned payloads via explicit `event_version` fields.
- Canonical payload/metadata structure is suitable for deterministic load-time transforms.

### src/event_store.py

- Read paths (`load_stream`, `load_all`) are the correct single integration point for automatic upcasting.
- Raw DB retrieval remains available for immutability verification and integrity hashing over persisted bytes.

### src/aggregates/agent_session.py + src/models/domain_event_types.py

- Session lifecycle progression (`initialized` -> `context_loaded` -> `credit_analysis_completed`) is explicit and replayable.
- Missing completion after context load is detectable from persisted history alone and is sufficient to drive `NEEDS_RECONCILIATION`.
