# Quickstart — Compliance Record & Audit Ledger

## Purpose

Validate Feature 4 write-side governance behavior end-to-end using real EventStore persistence.

## Prerequisites

- Python environment configured for the repository.
- PostgreSQL running and reachable by project test configuration.
- Existing migrations/schema already applied for EventStore tables.

## 1) Run unit tests for new aggregates

- Run compliance aggregate unit tests.
- Run audit ledger aggregate unit tests.
- Confirm replay determinism and invalid transition/link rejections.

Expected outcome:

- All new unit tests pass.
- Guard failures are explicit and deterministic.

Executed evidence:

- `uv run pytest tests/unit/test_compliance_record.py tests/unit/test_audit_ledger.py -q`
- Result: `11 passed`

## 2) Run integration tests against real PostgreSQL

- Execute integration tests that invoke command handlers and persist events.
- Load stream histories from EventStore and replay into aggregates.

Expected outcome:

- Compliance and audit events are persisted in real DB.
- Replayed aggregate state matches assertions.
- Metadata (`correlation_id`, `causation_id`) is present and chainable.

Executed evidence:

- `uv run pytest tests/integration/test_compliance_handlers_integration.py tests/integration/test_audit_handlers_integration.py tests/integration/test_compliance_audit_metadata_integration.py tests/integration/test_compliance_replay_integration.py tests/integration/test_audit_replay_integration.py tests/integration/test_trace_chain_coherence_integration.py -q`
- Result: `7 passed`

## 3) Verify multi-stream governance flow (if implemented)

- Execute scenario where one governance action appends related events across multiple streams atomically.

Expected outcome:

- Either all intended events are persisted, or none are.
- No partial cross-stream writes are observed.

## 4) Evidence capture for feature documentation

Record in feature docs:

- test names run
- pass/fail summary
- key assertions validated (readiness guards, audit link chain)
- any constraints explicitly deferred (projections/MCP/dashboard/upcasting/integrity)

Recorded for this feature:

- Compliance replay tests: pass
- Audit replay tests: pass
- Cross-stream trace coherence tests: pass
- Full suite validation: `uv run pytest -q` → `48 passed`

## 5) Scope safety check

Before finalizing, confirm:

- No projection/read-side implementation was added.
- No dashboard/MCP/orchestration expansion was introduced.
- No history rewrite/upcasting implementation was introduced.

Completion check:

- Confirmed: no projections, MCP, Streamlit, LangGraph, upcasting, or integrity work introduced.
- README updated only to reflect implemented Feature 4 scope (no setup/command workflow changes).
