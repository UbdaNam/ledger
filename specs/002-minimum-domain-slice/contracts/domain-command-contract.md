# Contract: Minimum Domain Slice Command & Aggregate Interface

## Scope

Internal Python contract for Feature 2. No HTTP/REST contract is introduced.

## Required Files

- `src/aggregates/loan_application.py`
- `src/aggregates/agent_session.py`
- `src/commands/handlers.py`

## Aggregate Contracts

### LoanApplication

- Must support replay from persisted `StoredEvent` sequence.
- Must expose explicit apply behavior for:
  - `loan.application_submitted`
  - `loan.credit_analysis_completed`
- Must enforce minimum lifecycle validation rules for this feature.

### AgentSession

- Must support replay from persisted `StoredEvent` sequence.
- Must expose explicit apply behavior for:
  - `agent.session_context_loaded`
  - `agent.credit_analysis_completed`
- Must enforce context-first validation before accepting credit-analysis completion.

## Command Handler Contracts

### `handle_submit_application(command, event_store) -> list[StoredEvent]`

- Required flow:
  1. Load relevant stream history via EventStore.
  2. Replay `LoanApplication` aggregate.
  3. Validate submission rules.
  4. Produce domain event(s).
  5. Append via EventStore with expected version.
- Rejection behavior:
  - Raise domain error on invalid lifecycle/input.
  - Must not append invalid event(s).

### `handle_credit_analysis_completed(command, event_store) -> list[StoredEvent]`

- Required flow:
  1. Load loan + session stream histories via EventStore.
  2. Replay both aggregates.
  3. Validate context-first and lifecycle preconditions.
  4. Produce completion event(s).
  5. Append via EventStore with expected version checks.
- Rejection behavior:
  - Reject missing/invalid session context history.
  - Must not append completion events on invalid history.

## Persistence Guarantees

- EventStore remains sole source of truth.
- Handler results are derived from persisted history + persisted appends.
- No fabricated aggregate or command-success outcomes.

## Test Contract

- Unit tests for each aggregate replay + rule enforcement.
- Unit tests for handler validation logic.
- Integration tests executing handlers against real PostgreSQL-backed EventStore and asserting persisted events.
