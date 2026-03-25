# Phase 0 Research — CQRS Read Models & Projection Daemon

## Decision 1: Use global event ordering (`events.global_position`) as projection input order

- Decision: Projection daemon consumes events in ascending `global_position` only.
- Rationale: Guarantees deterministic cross-stream ordering and replay reproducibility.
- Alternatives considered:
  - Per-stream ordering only (rejected: cannot provide consistent cross-stream projection state).
  - Outbox-driven read model updates (rejected for this feature: outbox is integration-oriented and not canonical read-side replay feed).

## Decision 2: Reuse `projection_checkpoints` for per-projection progress

- Decision: Track `last_seen_global_position` per projection name in `projection_checkpoints`.
- Rationale: Existing schema already provides durable checkpoint storage with minimal surface area.
- Alternatives considered:
  - Single global daemon checkpoint only (rejected: weak isolation between projections).
  - In-memory checkpoints (rejected: not restart-safe).

## Decision 3: Create three dedicated read-model tables

- Decision: Add separate projection tables for `ApplicationSummary`, `AgentPerformance`, and `ComplianceAudit`.
- Rationale: Keeps query models purposeful, evolvable, and independently testable.
- Alternatives considered:
  - One denormalized mega-table (rejected: poor maintainability and mixed query concerns).
  - On-demand aggregate replay for every read (rejected: inefficient for read-heavy workflows).

## Decision 4: Keep projection logic idempotent and upsert-based

- Decision: Projection appliers are designed so reprocessing same event range does not corrupt state.
- Rationale: Supports restart safety, rebuild tooling, and operational resilience.
- Alternatives considered:
  - Insert-only projection rows (rejected: difficult to maintain current-state views).
  - Non-idempotent mutable operations (rejected: high duplication risk after restart).

## Decision 5: Treat lag as explicit CQRS read concern

- Decision: Lag is measured as `max(global_position) - checkpoint` and surfaced as operational metadata.
- Rationale: Makes eventual consistency observable without conflating read lag with write correctness.
- Alternatives considered:
  - Hiding lag from operators (rejected: weak operational clarity).
  - Blocking writes when lag exists (rejected: violates CQRS separation and availability goals).

## Decision 6: Support deterministic full rebuild from persisted history

- Decision: Rebuild flow resets projection tables/checkpoints and replays all events from position 1.
- Rationale: Ensures reproducibility, backfill safety, and disaster recovery readiness.
- Alternatives considered:
  - Manual row edits to repair projections (rejected: non-reproducible and error-prone).
  - Snapshot-only restore without replay (rejected: weaker auditability).

## Decision 7: Scope discipline for future compatibility

- Decision: Plan includes explicit compatibility notes for later MCP/Streamlit consumption but implements no such features now.
- Rationale: Maintains roadmap readiness without scope creep.
- Alternatives considered:
  - Building MCP resources now (rejected: out of approved scope).
  - Building dashboard endpoints now (rejected: out of approved scope).

## Resolved Clarifications

All planning unknowns resolved:

- Daemon ordering source: `events.global_position`
- Checkpoint persistence strategy: existing `projection_checkpoints`
- Projection lag treatment: measurable, documented read concern only
- Rebuild semantics: deterministic replay from persisted history
- Scope boundaries: MCP/Streamlit/LangGraph/upcasting/integrity remain deferred
