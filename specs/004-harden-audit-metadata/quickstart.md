# Quickstart: Foundation Hardening & Audit Metadata

## Prerequisites

- Python 3.12+
- PostgreSQL reachable via `DATABASE_URL`
- Existing Feature 1/2/3 baseline present and passing

## 1) Review baseline before hardening

Confirm current core files:

- `src/models/events.py`
- `src/event_store.py`
- `src/aggregates/loan_application.py`
- `src/aggregates/agent_session.py`
- `src/commands/handlers.py`

Confirm existing tests:

- `tests/unit/test_loan_application.py`
- `tests/unit/test_agent_session.py`
- `tests/integration/test_command_handlers_integration.py`
- `tests/test_concurrency.py`

## 2) Implement hardening changes

### Metadata hardening

- Add consistent `correlation_id` and `causation_id` support for newly appended events.
- Ensure handlers pass and propagate metadata through real EventStore append paths.

### Session guard hardening

- Track explicit model-version context in `AgentSession` when context is loaded.
- Reject ambiguous/invalid completion flows when model-version assumptions fail.

### Lifecycle clarity hardening

- Refine lifecycle/state readability for `LoanApplication` and `AgentSession`
  without adding final-scope aggregates.

### Concurrency loser behavior hardening

- Document and implement loser-side handling as:
  - reload latest history
  - replay aggregate state
  - re-evaluate command validity
- Do not perform blind retries.

## 3) Add/extend tests

Add coverage for:

- metadata persistence and correctness in persisted events
- model-version guard behavior (valid and invalid paths)
- loser-side reload → replay → re-evaluate behavior

Use real PostgreSQL-backed paths for persistence claims.

## 4) Run validation commands

- Full suite:
  - `uv run pytest -q`
- Focused hardening runs (example groups):
  - metadata-focused tests
  - session model-version guard tests
  - concurrency loser re-evaluation tests

## 5) Operational correctness notes

- Event store remains sole source of truth.
- No fake execution evidence is allowed.
- Business rules remain in aggregates/handlers.
- Deferred scope remains out of this hardening feature.
