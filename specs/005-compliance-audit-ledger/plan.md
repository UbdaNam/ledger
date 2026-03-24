# Implementation Plan: Compliance Record & Audit Ledger

**Branch**: `005-compliance-audit-ledger` | **Date**: 2026-03-24 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-compliance-audit-ledger/spec.md`

## Summary

Feature 4 extends the current event-sourced foundation with two new write-side
domain aggregates: `ComplianceRecord` and `AuditLedger`. The feature adds explicit
compliance lifecycle governance and cross-stream audit traceability while keeping
EventStore authoritative, preserving deterministic replay, and avoiding deferred
infrastructure (projections, MCP, dashboards, orchestration expansion).

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `asyncpg`, `pydantic`, `pytest`, `pytest-asyncio`  
**Storage**: PostgreSQL via existing EventStore tables (`events`, `event_streams`, `outbox`)  
**Testing**: `pytest` unit + real PostgreSQL-backed integration tests  
**Target Platform**: Local dev + CI with PostgreSQL connectivity  
**Project Type**: Single backend project (event store + aggregates + handlers)  
**Performance Goals**: Preserve current write-side correctness/concurrency behavior while adding governance aggregates  
**Constraints**: No projections/read-side work, no MCP/dashboard, no upcasting/integrity subsystem changes, no fake execution  
**Scale/Scope**: Narrow write-side domain expansion for compliance/audit aggregates and handler flows only

## Baseline Review Findings (Pre-Work)

- EventStore append/load paths are stable and already enforce optimistic concurrency and atomic multi-stream writes.
- Metadata hardening (`correlation_id`, `causation_id`) is available and can be reused for compliance/audit trace linkage.
- Existing aggregates (`LoanApplication`, `AgentSession`) demonstrate deterministic replay and domain guard patterns suitable for extension.
- Existing handlers orchestrate aggregate load/replay/decide/append and are the correct ingress point for new compliance/audit flows.
- Current domain event catalog lacks compliance/audit events and requires additive expansion.

## Aggregate Responsibilities

### ComplianceRecord

- Owns application compliance lifecycle state.
- Tracks check outcomes and readiness for downstream decisioning.
- Enforces compliance transition invariants (e.g., no readiness before required checks).
- Reconstructs all state through replay only.

### AuditLedger

- Owns append-only audit action chain state for governance traceability.
- Stores and validates linkage between actions via `correlation_id`/`causation_id`.
- Prevents orphan or context-free audit entries.
- Reconstructs linked history deterministically through replay.

## Event Catalog Design

### Compliance events (new)

- `compliance.record_initialized`
- `compliance.check_recorded`
- `compliance.readiness_marked`

### Audit events (new)

- `audit.ledger_initialized`
- `audit.entry_recorded`
- `audit.link_chain_extended`

Event payload strategy:

- include aggregate identity keys (`application_id`, `audit_ledger_id` where applicable)
- include business fields needed for deterministic replay (check name/outcome, readiness reason, action type, linked stream/action references)
- preserve trace metadata in event metadata (`correlation_id`, `causation_id`)

## Metadata Propagation Strategy

- Metadata ingress remains command-handler boundary.
- Handlers normalize/provide `correlation_id` and `causation_id` for all compliance/audit events.
- Compliance and audit events persist through real EventStore append calls only.
- Cross-stream linkage uses shared correlation context and explicit causation chains.

## Handler Flow Design

- Add narrowly-scoped command/handler flows for compliance and audit actions.
- Flow pattern: load stream history → replay aggregate → validate invariants → emit event(s) → append via EventStore.
- Use atomic multi-stream append only where a single governance action must mutate more than one stream together.
- Keep business rules inside aggregates/handlers (not docs/UI or external orchestration glue).

## Implementation Alignment Notes (Phase 1 Findings Applied)

- Existing `LoanApplication` and `AgentSession` orchestration remained unchanged for
  prior features, while new compliance/audit flows were added as parallel,
  narrowly-scoped handlers.
- `ComplianceRecord` and `AuditLedger` are connected through trace metadata and
  explicit link references, not projection-side coupling.
- Supporting event catalogs and payload validators were implemented in
  `src/models/domain_event_types.py` and `src/models/events.py`.

## Replay Determinism Strategy

- ComplianceRecord and AuditLedger apply methods are pure replay transitions.
- Unknown/unrelated events are ignored safely by each aggregate.
- All derived state comes from ordered `StoredEvent` history.
- Determinism verified by replaying same event list multiple times with equal state output.

## Testing Strategy

### Unit coverage

- `ComplianceRecord` replay determinism and lifecycle guard tests.
- `AuditLedger` replay determinism and trace-link validation tests.
- Invalid transition/orphan-link rejection tests.

### Integration coverage (real PostgreSQL-backed)

- Handler flows persist compliance and audit events via real EventStore.
- Persisted events replay into expected ComplianceRecord and AuditLedger state.
- Trace linkage across related events is preserved and verifiable from loaded history.
- No mocked persistence for governance correctness claims.

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Compliance/audit state is derived from persisted event history through aggregate replay.
- [x] **No Fake Execution**: Plan requires real execution and real persistence-backed tests for all correctness claims.
- [x] **Domain Logic Enforcement**: Compliance lifecycle and audit-link invariants are enforced in aggregates/handlers.
- [x] **Structure & Submission Fidelity**: Scope stays within required files and write-side hardening.
- [x] **CQRS Discipline**: No projection/read-side authority is introduced.
- [x] **Real Testing**: Unit + integration tests cover replay, linkage, and real persistence flows.
- [x] **Honest Presentation**: Future compatibility for projections/MCP/dashboard/orchestration is documented without implementing them.
- [x] **History-Preserving Evolution**: Event catalog is additive; no historical rewrite.
- [x] **Tradeoff Rule**: Design prefers correctness, traceability, and replayability over shortcuts.

## Project Structure

### Documentation (this feature)

```text
specs/005-compliance-audit-ledger/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── compliance-audit-ledger-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── aggregates/
│   ├── compliance_record.py
│   ├── audit_ledger.py
│   ├── loan_application.py
│   └── agent_session.py
├── commands/
│   ├── models.py
│   └── handlers.py
├── models/
│   ├── events.py
│   └── domain_event_types.py
└── event_store.py

tests/
├── unit/
├── integration/
└── fixtures/
```

**Structure Decision**: Keep the existing single-project event-sourced layout and
add only the minimal domain files/tests needed for compliance and audit aggregates.

## Post-Design Constitution Re-check

- [x] Event truth remains primary.
- [x] No fake execution paths introduced.
- [x] Business rules stay in domain logic.
- [x] Scope discipline maintained (no deferred infrastructure implementation).

## Completion Constitution Re-check

- [x] Event truth remains primary through real EventStore-backed replay.
- [x] No fabricated compliance outcomes or audit trails were introduced.
- [x] Compliance and audit invariants are enforced in aggregates/handlers.
- [x] Deferred components (projections/MCP/Streamlit/LangGraph/upcasting/integrity) remain out of scope.

## Complexity Tracking

No constitution violations requiring exception handling.
