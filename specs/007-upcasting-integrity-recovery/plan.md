# Implementation Plan: Upcasting, Integrity & Gas Town Recovery

**Branch**: `007-upcasting-integrity-recovery` | **Date**: 2026-03-25 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/007-upcasting-integrity-recovery/spec.md`

## Summary

Feature 7 adds resilience and trustworthiness to the event-sourced backend with:

1. load-time event upcasting for historical compatibility,
2. SHA-256 tamper-evident integrity chain verification over persisted history, and
3. Gas Town recovery via `reconstruct_agent_context()` from persisted `AgentSession` streams.

The implementation preserves immutable stored events, keeps EventStore as source of truth,
and classifies unresolved crash-state sessions as `NEEDS_RECONCILIATION`.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `asyncpg`, `pydantic`, `pytest`, `pytest-asyncio`, Python stdlib `hashlib`  
**Storage**: PostgreSQL (`events`, `event_streams`, `outbox`)  
**Testing**: `pytest` with unit + real PostgreSQL integration coverage  
**Target Platform**: Linux/Windows/macOS dev + CI with PostgreSQL  
**Project Type**: Single backend project  
**Performance Goals**: Deterministic replay and verification; bounded-memory context reconstruction for long session history  
**Constraints**: No history rewrite, no fake recovery, no MCP/Streamlit/LangGraph/bonus packaging in this feature  
**Scale/Scope**: Core upcasting + integrity + recovery only, future-compatible with MCP/dashboard consumers

## Baseline Review Findings (Pre-Design)

- `EventStore.load_stream()` and `EventStore.load_all()` currently return raw `StoredEvent` rows with no upcasting stage.
- Stored payloads and metadata are canonicalized at append, supporting deterministic hash input.
- `AgentSession` lifecycle currently tracks `initialized` -> `context_loaded` -> `credit_analysis_completed`.
- Session crash ambiguity can be detected when context is loaded but completion is absent.
- Projection subsystem exists but must remain out of integrity/recovery responsibility for this feature.

## Upcaster Design

### Target modules

- `src/upcasting/registry.py`: `UpcasterRegistry` and registration/dispatch utilities
- `src/upcasting/upcasters.py`: concrete upcaster functions and version-map declaration

### Load-path integration approach

- Add optional upcasting in EventStore read paths (`load_stream`, `load_all`) through registry application.
- Upcasting executes on read result objects only; persisted rows remain unchanged.
- Registry behavior: - keyed by (`event_type`, `from_version`) - deterministic chain application until `target_version` - explicit error when no transition exists for required step

### Initial versioned events needing upcasters now

Planned initial support set (driven by current domain shape):

- `agent.session_context_loaded` v1 -> v2 - ensure `model_version` field exists - inference rule: if unavailable in payload, set `null`
- `agent.credit_analysis_completed` v1 -> v2 - ensure `model_version` field exists - inference rule: if unavailable, set `null`
- `loan.credit_analysis_completed` v1 -> v2 - ensure new optional compatibility field(s) are added as `null` unless deterministically derivable

Registry remains extensible for future event families.

## Conservative Inference Rules

- Upcasters must never guess domain-critical values.
- If deterministic inference is impossible, new fields are set to `null`.
- Any inferred value must be reproducible from existing payload/metadata only.
- Upcast result carries explicit `inference_notes` metadata for transparency.
- Unknown legacy enum/value cases are normalized to `null` plus note, not remapped to speculative defaults.

## Integrity Chain Design

### Target modules

- `src/integrity/audit_chain.py`: chain construction + verification primitives

### Hash material and chaining

For each persisted event in global order, compute:

- `event_fingerprint = SHA256(canonical(event_id, stream_id, stream_position, global_position, event_type, event_version, payload, metadata, recorded_at))`
- `link_hash = SHA256(previous_link_hash + event_fingerprint)`

Where genesis `previous_link_hash` is a stable constant.

### Verification behavior

- Recompute links from persisted history.
- Verification result includes: - `is_valid` - `evaluated_count` - `first_failing_global_position` (nullable) - `expected_hash` / `actual_hash` at failure
- Tamper detection is explicit and testable by controlled payload mutation in integration tests.

## Gas Town Recovery Design

### Target modules

- `src/integrity/gas_town.py`: `reconstruct_agent_context()` and recovery models

### Reconstruction behavior

`reconstruct_agent_context(session_id)`:

1. Load persisted `agent-session:{session_id}` history from EventStore (with upcasting applied on read).
2. Replay to identify:
   - last completed action
   - whether context was loaded
   - whether completion was recorded
3. Summarize older context into bounded digest (event counts, phase transitions, key model-version transitions).
4. Preserve recent critical events verbatim (tail window + milestone events).
5. Emit recovery status:
   - `READY_TO_CONTINUE` when replay indicates safe completion boundary
   - `NEEDS_RECONCILIATION` when partial/incomplete state exists

### Partial-state detection rules

- If lifecycle is `context_loaded` without `credit_analysis_completed`, mark `NEEDS_RECONCILIATION`.
- If conflicting or malformed completion signals exist after upcasting, mark `NEEDS_RECONCILIATION`.
- Recovery does not synthesize missing decisions.

## Testing Strategy

### Unit tests

- `tests/test_upcasting.py` - registry dispatch, chained transformations, deterministic output - null fallback rules and inference-note behavior - unknown/missing upcaster error behavior
- `tests/test_gas_town.py` - session reconstruction status classification - context summarization + critical-event preservation - partial/incomplete flow -> `NEEDS_RECONCILIATION`
- `tests/unit/test_integrity_chain.py` - deterministic chain-link construction - mismatch detection behavior on synthetic event lists

### Integration tests (real PostgreSQL-backed)

- Upcasting immutability test: - persist legacy-version event rows - load via upcasting path - verify transformed read shape and unchanged raw stored payload/version in DB
- Integrity verification test: - compute/verify chain on persisted history (pass) - controlled tamper mutation in test DB - verify fail + first failing position surfaced
- Gas Town recovery integration test: - persist session streams representing complete and partial crash-like endings - reconstruct from event store only - verify status and context output correctness

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Feature reads persisted events only; no alternate authoritative store introduced.
- [x] **No Fake Execution**: Upcast/integrity/recovery outputs are derived from real persisted history.
- [x] **Domain Logic Enforcement**: No new write-side rule bypass; recovery is read/replay-only and flags unresolved states.
- [x] **Structure & Submission Fidelity**: Deliverables limited to specified modules/tests/docs.
- [x] **CQRS Discipline**: Integrity and recovery remain non-authoritative read/replay concerns.
- [x] **Real Testing**: Plan includes unit + PostgreSQL integration verification for upcasting, immutability, tamper detection, and crash recovery.
- [x] **Honest Presentation**: Future MCP/dashboard compatibility is documented only; no implementation here.
- [x] **History-Preserving Evolution**: Upcasting is load-time; no event rewrite.
- [x] **Tradeoff Rule**: Deterministic correctness prioritized over convenience in inference and recovery decisions.

## Project Structure

### Documentation (this feature)

```text
specs/007-upcasting-integrity-recovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── upcasting-integrity-recovery-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── upcasting/
│   ├── registry.py
│   └── upcasters.py
├── integrity/
│   ├── audit_chain.py
│   └── gas_town.py
├── event_store.py
└── models/

tests/
├── unit/
│   └── test_integrity_chain.py
├── integration/
│   ├── test_upcasting_integration.py
│   ├── test_integrity_chain_integration.py
│   └── test_gas_town_integration.py
├── test_upcasting.py
└── test_gas_town.py
```

**Structure Decision**: Extend the existing single backend structure with focused `upcasting` and `integrity` modules and real persistence-backed integration tests.

## Post-Design Constitution Re-check

- [x] Event truth remains primary and immutable.
- [x] No fake execution/recovery behavior introduced.
- [x] Upcasting strategy is history-preserving and deterministic.
- [x] Scope discipline maintained (no MCP/Streamlit/LangGraph/bonus packaging).

## Complexity Tracking

No constitution violations requiring exception handling.

## Feature Completion Evidence (Post-Implementation)

### Deferred-scope implementation verification

Repository scan and targeted review confirm no accidental implementation of deferred areas for this feature:

- no MCP interfaces/endpoints added
- no Streamlit/dashboard code added
- no LangGraph UI orchestration wiring added
- no bonus what-if/regulatory packaging workflow added

Implemented scope remains restricted to:

- `src/upcasting/*`
- `src/integrity/*`
- load-path integration in `src/event_store.py`
- associated unit/integration tests only

### Final constitution re-check

- [x] Event store remains authoritative source of truth
- [x] Upcasting remains load-time and non-mutating to persisted rows
- [x] Integrity verification uses persisted canonical event data
- [x] Gas Town recovery reconstructs from persisted event history only
- [x] Partial/incomplete states are classified as `NEEDS_RECONCILIATION`
- [x] No deferred-scope features were implemented
- [x] Real unit and PostgreSQL-backed integration tests executed and passing
