# Research: System Verification & Readiness

## Decision 1: Concurrency proof uses real EventStore append path

- **Decision**: Implement `tests/test_concurrency.py` using `EventStore.append` with a real PostgreSQL connection and no mocked persistence.
- **Rationale**: Constitution requires no fake execution and event-store truth for correctness claims.
- **Alternatives considered**:
  - Mocked repository/unit-only race tests: rejected because they cannot prove real optimistic concurrency behavior.
  - Synthetic logs/evidence files: rejected because they violate no-fake-proof rules.

## Decision 2: Deterministic seed-then-race strategy

- **Decision**: Seed a unique stream to known version 1, then launch two concurrent appends with `expected_version=1`.
- **Rationale**: Removes ambiguity from initial stream state and makes one-success/one-failure assertion deterministic.
- **Alternatives considered**:
  - Empty-stream race with `expected_version=0`: workable but less explicit for post-seed assertions.
  - Multi-event seed baseline: unnecessary complexity for interim proof.

## Decision 3: Exception-aware concurrent execution capture

- **Decision**: Use `asyncio.gather(..., return_exceptions=True)` to collect one success and one `OptimisticConcurrencyError` outcome explicitly.
- **Rationale**: Ensures both concurrent results are observed and asserted in one run.
- **Alternatives considered**:
  - Sequential append simulation: rejected because it is not concurrent proof.
  - Fire-and-forget tasks without structured capture: rejected due to flaky evidence quality.

## Decision 4: Persisted-state assertions are mandatory evidence

- **Decision**: After race, assert stream version, stream positions, and event count from `load_stream`/`stream_version` results.
- **Rationale**: Confirms actual persisted state rather than relying on return values alone.
- **Alternatives considered**:
  - Assert only one exception and one success result: insufficient proof without persisted-state verification.

## Decision 5: Documentation-first reviewer reproducibility

- **Decision**: Finalize README commands and `DOMAIN_NOTES.md` as runnable and aligned with repository paths and current architecture.
- **Rationale**: Submission-readiness requires reviewer reproducibility and scope clarity.
- **Alternatives considered**:
  - Minimal README patch: rejected because anti-gap requirements demand complete reviewer workflow.

## Decision 6: Architecture notes as source inputs

- **Decision**: Provide architecture-diagram-ready notes file/section with component map and flow traceability to code paths.
- **Rationale**: Meets interim presentation requirement even if no image is created in this feature.
- **Alternatives considered**:
  - Deferring architecture notes to later: rejected because interim submission requires concrete architecture explanation now.

## Validation of Existing Work

- Feature 1 and Feature 2 critical paths reviewed before planning new work:
  - EventStore is active source-of-truth implementation.
  - Cross-stream atomic append API exists and is used by dual-stream handler flow.
  - Current tests execute against real PostgreSQL-backed paths.

## Clarification Status

All planning unknowns resolved with explicit design choices:

- Concurrency seed approach: fixed and deterministic.
- Concurrent execution method: fixed and assertable.
- Proof assertions: one success, one `OptimisticConcurrencyError`, persisted stream checks.
- Documentation finalization scope: explicit and complete.
