# Quickstart: System Verification & Readiness (Feature 3)

## Prerequisites

- Python 3.12+
- PostgreSQL reachable via `DATABASE_URL`
- Feature 1 and Feature 2 implementation present

## 1) Validate baseline before Feature 3 additions

- Confirm EventStore and domain files exist:
  - `src/event_store.py`
  - `src/commands/handlers.py`
  - `src/aggregates/loan_application.py`
  - `src/aggregates/agent_session.py`
- Confirm cross-stream atomic append method exists:
  - `EventStore.append_to_streams_atomic`

## 2) Implement concurrency proof

- Add `tests/test_concurrency.py`.
- Seed a unique stream to known baseline version.
- Launch two concurrent writes with identical `expected_version`.
- Assert one success and one `OptimisticConcurrencyError`.
- Assert persisted stream event count, version, and positions.

## 3) Finalize reviewer documentation

- Update `README.md` with:
  - dependency installation
  - PostgreSQL config
  - schema apply command
  - full test run command
  - isolated concurrency proof command
- Verify `pyproject.toml` matches executed commands.
- Create/refine `DOMAIN_NOTES.md` with architecture boundaries and deferred scope.
- Add architecture-diagram-ready notes source.

## 4) Run verification

- Run full tests and confirm concurrency proof passes on real DB.
- Ensure evidence referenced in docs comes from real command output.

## 5) Submission readiness checks

- Confirm deferred scope remains unimplemented.
- Confirm documentation and proof are reviewer reproducible.
- Confirm constitution alignment: event truth, no fake execution, presentable delivery.
