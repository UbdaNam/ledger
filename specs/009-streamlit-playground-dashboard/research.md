# Phase 0 Research — Streamlit Playground Dashboard

## Decision 1: Use MCP server as primary dashboard backend adapter

- Decision: Route dashboard writes and reads through `LedgerMCPServer` (`call_tool`, `read_resource`) as the default integration path.
- Rationale: MCP already expresses command/query boundaries, typed errors, and resource loading policy over real persisted state.
- Alternatives considered:
  - Direct command handler and projection calls from UI (rejected: weaker separation and higher coupling).
  - New dashboard-specific API service (rejected: unnecessary scope expansion for this feature).

## Decision 2: Keep Streamlit strictly presentation-only

- Decision: Place only view orchestration, user input capture, and rendering logic in Streamlit modules.
- Rationale: Constitution requires domain rules in aggregates/handlers and event store as source of truth.
- Alternatives considered:
  - Implementing lifecycle precondition checks in UI (rejected: duplicates business logic).
  - Maintaining derived authoritative state in Streamlit session memory (rejected: violates event-truth principle).

## Decision 3: Build near-real-time visibility with explicit refresh controls

- Decision: Support manual refresh and interval-based auto-refresh with visible recency indicators.
- Rationale: Provides demo-friendly responsiveness without hiding eventual consistency realities.
- Alternatives considered:
  - Hidden background polling only (rejected: lower operator clarity).
  - Websocket streaming implementation (rejected: unnecessary complexity for scoped dashboard feature).

## Decision 4: Event feed reads persisted history in global order

- Decision: Populate feed from event-store global sequence with optional incremental cursor (`after_global_position`).
- Rationale: Guarantees chronological, source-of-truth event display and avoids fabricated updates.
- Alternatives considered:
  - Building feed from projection snapshots only (rejected: can omit raw chronology and exceptions).
  - Simulated in-memory feed for UX smoothness (rejected: violates no-fake-execution principle).

## Decision 5: Preserve projection-first read policy with explicit exceptions

- Decision: Use MCP resources for application/compliance/agent/health panels and explicit stream-exception resources for audit/session replay.
- Rationale: Aligns with established CQRS discipline and existing MCP contracts.
- Alternatives considered:
  - Always reading direct streams for every panel (rejected: harms projection value and clarity).
  - Ignoring stream-exception resources (rejected: weakens audit and recovery demonstration).

## Decision 6: Label sample input as seed-only and still execute real commands

- Decision: Provide sample ID and payload generation controls marked as demo input only, then submit via real command-side MCP tools.
- Rationale: Supports walkthrough speed while preserving authenticity of outputs.
- Alternatives considered:
  - Pre-baked static demo outputs (rejected: fake state).
  - Hardcoded DB inserts bypassing handlers (rejected: bypasses domain enforcement).

## Decision 7: Verification strategy combines focused adapter tests and manual E2E demo

- Decision: Keep automated UI testing minimal; emphasize backend-invocation adapter tests and a repeatable manual demo path.
- Rationale: Streamlit UI automation is high-friction; core risk is correctness of backend invocation and persisted-state reflection.
- Alternatives considered:
  - No automated tests (rejected: insufficient confidence in invocation correctness).
  - Full browser/UI automation suite now (rejected: disproportionate effort for scoped feature).

## Decision 8: Recovery and integrity views consume existing backend capabilities only

- Decision: Reuse `run_integrity_check`, ledger health resource, and session recovery data already exposed by backend/MCP.
- Rationale: Meets requirements without re-implementing recovery or integrity semantics in dashboard code.
- Alternatives considered:
  - New dashboard-specific recovery logic (rejected: logic duplication and scope creep).
  - Omitting recovery in MVP (rejected: required by feature acceptance outcomes).

## Resolved Clarifications

All planning unknowns were resolved:

- Backend integration approach: MCP-first wrappers with thin shared calls only when needed.
- Near-real-time model: explicit manual + interval refresh with recency/lag indicators.
- Panel coverage: controls, event feed, status, compliance/audit, agent/session, health/integrity/recovery.
- Sample input policy: allowed as seed input only; outputs from real execution only.
- Verification: adapter-level automated checks plus manual end-to-end demo validation path.
