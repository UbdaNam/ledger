# Quickstart: Minimum Domain Slice (Feature 2)

## Prerequisites

- Feature 1 EventStore Core implemented and runnable.
- Python 3.12 environment configured.
- PostgreSQL reachable via `DATABASE_URL`.

## 1) Confirm Feature 1 baseline

- Verify `src/event_store.py`, `src/schema.sql`, and `src/models/events.py` are available.
- Ensure schema is already applied to PostgreSQL.

## 2) Implement required domain files

- `src/aggregates/loan_application.py`
- `src/aggregates/agent_session.py`
- `src/commands/handlers.py`

## 3) Implement minimum event catalog and apply methods

- Add explicit aggregate apply/replay behavior for:
  - `loan.application_submitted`
  - `loan.credit_analysis_completed`
  - `agent.session_context_loaded`
  - `agent.credit_analysis_completed`

## 4) Implement command handler flows

- `handle_submit_application`:
  - load stream history
  - replay `LoanApplication`
  - validate rules
  - append emitted events through EventStore
- `handle_credit_analysis_completed`:
  - load loan and session histories
  - replay `LoanApplication` + `AgentSession`
  - enforce context-first validation
  - append emitted events through EventStore

## 5) Unit test coverage

- Aggregate replay + transition tests for `LoanApplication`.
- Aggregate replay + context-first tests for `AgentSession`.
- Handler validation tests for valid and invalid command paths.

## 6) Integration test coverage (real persistence)

- Run handlers against real PostgreSQL-backed EventStore.
- Verify appended events persisted in stream history.
- Verify invalid paths append nothing.

## 7) Scope and constitution verification

- Confirm no out-of-scope components were added (ComplianceRecord, AuditLedger,
  projections, MCP, Streamlit, LangGraph, upcasting, integrity, dashboard).
- Confirm all command outcomes are replay/persistence-backed and non-fabricated.
- Confirm business rules remain in aggregate/handler domain logic.

## 8) Implementation validation evidence (2026-03-21)

- Implemented files:
  - `src/aggregates/loan_application.py`
  - `src/aggregates/agent_session.py`
  - `src/commands/handlers.py`
  - `tests/unit/test_loan_application.py`
  - `tests/unit/test_agent_session.py`
  - `tests/unit/test_command_handlers_unit.py`
  - `tests/integration/test_command_handlers_integration.py`
- Test command executed:
  - `python -m pytest tests/unit/test_loan_application.py tests/unit/test_agent_session.py tests/unit/test_command_handlers_unit.py tests/integration/test_command_handlers_integration.py -q`
- Result:
  - `13 passed`
- Replay/persistence evidence:
  - Handlers append through real `EventStore` only.
  - Integration tests assert persisted events in PostgreSQL streams and replay aggregate state from loaded history.
  - Integration includes atomicity regression: if session stream append is invalid (archived), loan stream event is not partially persisted.
