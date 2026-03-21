# Data Model: System Verification & Readiness

## Overview

Feature 3 adds verification artifacts and documentation entities rather than new
business-domain aggregates.

## Entities

### 1) ConcurrencyProofScenario

- **Purpose**: Defines deterministic setup for optimistic concurrency proof.
- **Fields**:
  - `stream_id` (unique test stream)
  - `seed_expected_version` (0)
  - `race_expected_version` (1)
  - `concurrent_attempt_count` (2)
- **Validation rules**:
  - exactly two concurrent attempts in race phase
  - both attempts use identical `expected_version`

### 2) ConcurrencyProofResult

- **Purpose**: Captures measurable proof outcomes from real execution.
- **Fields**:
  - `success_count`
  - `optimistic_concurrency_error_count`
  - `persisted_event_count`
  - `final_stream_version`
  - `final_stream_positions`
- **Validation rules**:
  - `success_count == 1`
  - `optimistic_concurrency_error_count == 1`
  - `persisted_event_count == 2` (seed + winner)
  - `final_stream_version == 2`
  - `final_stream_positions == [1, 2]`

### 3) ReadinessDocumentationSet

- **Purpose**: Reviewer-facing reproducibility and scope clarity artifacts.
- **Fields**:
  - `readme_verified` (bool)
  - `pyproject_verified` (bool)
  - `domain_notes_verified` (bool)
  - `architecture_notes_verified` (bool)
  - `deferred_scope_list` (list)
- **Validation rules**:
  - no required doc may remain placeholder-only
  - deferred scope list must match feature constraints exactly

### 4) InterimEvidenceRecord

- **Purpose**: Traceability between commands run and proof claims.
- **Fields**:
  - `test_command`
  - `observed_outcome_summary`
  - `source_files_referenced`
- **Validation rules**:
  - outcomes must derive from real test execution
  - evidence must reference repository files implementing the behavior

## Relationships

- `ConcurrencyProofScenario` produces `ConcurrencyProofResult`.
- `ReadinessDocumentationSet` references `InterimEvidenceRecord` for proof-backed claims.
- No new authoritative persistence schema is introduced; all state proofs derive
  from existing EventStore tables (`events`, `event_streams`, `outbox`).
