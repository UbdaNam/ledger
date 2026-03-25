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

### Phase 1 findings (T001-T005)

- Existing EventStore path already persisted event-level metadata JSON and was kept as the
  authoritative persistence path.
- Metadata hardening required consistent trace-key normalization (`correlation_id`,
  `causation_id`) and explicit handler propagation.
- AgentSession required explicit `context_model_version` state tracking and completion
  guards tied to that context.
- Lifecycle readability required additive clarity only (derived phase semantics), with no
  event-catalog expansion.
- Deferred scope remained untouched (ComplianceRecord, AuditLedger, projections, MCP,
  Streamlit, LangGraph, upcasting implementation, integrity).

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

- Unit hardening suite:
  - `python -m pytest tests/unit/test_event_metadata_trace.py tests/unit/test_agent_session_model_version.py tests/unit/test_agent_session.py tests/unit/test_loan_application.py -q`
- Integration hardening suite:
  - `python -m pytest tests/integration/test_event_metadata_persistence.py tests/integration/test_agent_session_model_version_integration.py tests/integration/test_concurrency_loser_reevaluation.py tests/integration/test_command_handlers_integration.py tests/test_concurrency.py -q`
- Full suite:
  - `python -m pytest -q`

### Observed outcomes (real execution)

- Unit hardening suite result: `18 passed`
- Integration hardening suite result: `10 passed`
- Full suite result: `30 passed`

### Hardening acceptance evidence

- Metadata round-trip:
  - submit and dual-stream completion flows persist and reload `correlation_id` and `causation_id`
    from stored event metadata.
- Model-version guards:
  - `AgentSession` tracks `context_model_version` from context-load history and enforces
    guarded completion decisions.
- Lifecycle/state clarity:
  - both aggregates expose explicit derived `lifecycle_phase` semantics with existing
    transition invariants preserved.
- Loser-side concurrency behavior:
  - loser path in completion handler is implemented and verified as
    reload → replay → re-evaluate (no blind retry append).

## 5) Operational correctness notes

- Event store remains sole source of truth.
- No fake execution evidence is allowed.
- Business rules remain in aggregates/handlers.
- Deferred scope remains out of this hardening feature.

### Documentation impact note

- `DOMAIN_NOTES.md` updated to reflect implemented metadata hardening, model-version
  guards, lifecycle clarity, and loser-side re-evaluation behavior.
- `README.md` setup/usage flow remained unchanged by this hardening pass.
