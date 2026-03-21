# Architecture Notes (Interim Source)

## Component Map

- `EventStore` (`src/event_store.py`)
  - responsibilities: append, atomic multi-stream append, load by stream, load globally, stream metadata/archive
- Aggregates
  - `LoanApplication` (`src/aggregates/loan_application.py`)
  - `AgentSession` (`src/aggregates/agent_session.py`)
- Command handlers (`src/commands/handlers.py`)
  - `handle_submit_application`
  - `handle_credit_analysis_completed`
- Persistence layer (PostgreSQL)
  - `event_streams`
  - `events`
  - `outbox`
- Tests
  - concurrency proof: `tests/test_concurrency.py`
  - integration validation: `tests/integration/test_command_handlers_integration.py`

## Write Flow Traceability

1. Command enters handler (`src/commands/handlers.py`).
2. Handler loads stream history from `EventStore.load_stream`.
3. Aggregate replay applies history to current state.
4. Aggregate decision method emits new domain event(s).
5. Handler persists via `EventStore.append` or `EventStore.append_to_streams_atomic`.
6. Event rows + outbox rows are committed transactionally in PostgreSQL.
7. Stream version is advanced only on successful commit.

## Concurrency Proof Traceability

- Test: `tests/test_concurrency.py`
- Proof path:
  - seed stream to version 1
  - race two appends with same `expected_version=1`
  - assert one success + one `OptimisticConcurrencyError`
  - re-read persisted stream and assert event count/version/positions

## Evidence Linkage

- Repro and command outcomes are recorded in:
  - `specs/003-system-verification-readiness/quickstart.md`
- Readiness and constitution pass records are stored in:
  - `specs/003-system-verification-readiness/plan.md`
