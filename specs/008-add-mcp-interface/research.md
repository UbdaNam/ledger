# Phase 0 Research — MCP Server & Tool/Resource Interface

## Decision 1: Keep MCP layer as thin orchestration over existing command handlers

- Decision: MCP tools call existing command handlers (and narrowly scoped new handlers only when gaps exist), rather than embedding business rules in MCP modules.
- Rationale: Preserves aggregate/handler rule authority and avoids duplicated lifecycle validation logic.
- Alternatives considered:
  - Implement business validation in MCP layer (rejected: violates domain-rule centralization).
  - Bypass handlers and append directly in MCP tool code (rejected: high risk to invariants and traceability).

## Decision 2: Add explicit typed MCP error envelope for all tool/resource failures

- Decision: Standardize errors as typed objects with `error_type`, `error_code`, `message`, `details`, `suggested_action`, and `retryable`.
- Rationale: LLM clients need machine-parseable failures and actionable guidance for next-step recovery.
- Alternatives considered:
  - Return unstructured error strings (rejected: weak automation safety).
  - Distinct ad-hoc schemas per tool without shared envelope (rejected: inconsistent client handling).

## Decision 3: Use projection-first reads for scalable resources

- Decision: Resource loaders read from projection tables by default (`application_summary_projection`, `agent_performance_projection`, `compliance_audit_projection`).
- Rationale: Aligns with CQRS read model intent and enables scalable dashboard/assistant consumption.
- Alternatives considered:
  - Read all resources directly from event streams (rejected: unnecessary replay cost for standard query use).

## Decision 4: Limit direct-stream resource reads to explicit architectural exceptions

- Decision: Restrict direct stream loading to `ledger://applications/{id}/audit-trail` and `ledger://agents/{id}/sessions/{session_id}`.
- Rationale: Audit chains and session replay are history-centric views where raw chronology is a first-class requirement.
- Alternatives considered:
  - No direct-stream resources at all (rejected: loses required audit/replay fidelity).
  - Broad direct-stream usage (rejected: undermines projection-first CQRS discipline).

## Decision 5: Express tool preconditions as structured metadata in tool definitions

- Decision: Each tool publishes machine-consumable preconditions and common failure causes in tool metadata.
- Rationale: Supports LLM action planning while keeping authoritative enforcement in domain logic.
- Alternatives considered:
  - Human-only prose descriptions (rejected: weaker LLM determinism).
  - Runtime-only failures without precondition docs (rejected: higher error loops and poor UX).

## Decision 6: Support full MCP lifecycle by introducing only narrowly scoped missing command support

- Decision: Reuse existing handlers for submit/credit/compliance/audit/integrity paths and add minimal new handler/model support only where currently missing (notably session start and explicit lifecycle step wrappers).
- Rationale: Meets required MCP tool surface while preserving existing architecture.
- Alternatives considered:
  - Re-architect command model for MCP-first only (rejected: unnecessary scope expansion).

## Decision 7: Verify MCP behavior with real PostgreSQL integration and MCP-only lifecycle test

- Decision: Add MCP unit tests plus PostgreSQL-backed integration tests, including `tests/test_mcp_lifecycle.py` that uses MCP operations only.
- Rationale: Constitution requires real-path verification and prohibits fabricated interface claims.
- Alternatives considered:
  - Unit-only coverage with mocked persistence (rejected: insufficient correctness evidence).

## Resolved Clarifications

All planning unknowns are resolved:

- MCP server structure: `server.py` + `tools.py` + `resources.py`
- error contract: shared typed envelope with suggested action support
- tool precondition expression: structured tool metadata, not duplicated business enforcement
- resource loading policy: projection-first with explicit direct-stream exceptions only
- lifecycle integration: full loan flow runnable through MCP operations only
- scope boundaries: no Streamlit, no LangGraph wiring, no bonus packaging in this feature
