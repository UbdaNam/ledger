# Contract: System Verification & Readiness

## Scope

Internal repository contract for Feature 3 deliverables and acceptance evidence.
No new external API surface is introduced.

## Required Deliverable Contract

- `tests/test_concurrency.py` must provide real PostgreSQL-backed optimistic concurrency proof.
- `README.md` must provide complete reviewer setup/run/verification workflow.
- `pyproject.toml` must match actual dependency and test execution requirements.
- `DOMAIN_NOTES.md` must reflect implemented architecture and deferred scope.
- Architecture diagram source notes must be present in documentation form.

## Concurrency Proof Contract

### Preconditions

1. EventStore connects to real PostgreSQL.
2. Schema is applied.
3. Test stream is uniquely created and seeded to known baseline version.

### Execution

1. Launch exactly two concurrent appends to same stream with same `expected_version`.
2. Capture all outcomes.

### Required Outcomes

- Exactly one append succeeds.
- Exactly one append fails with `OptimisticConcurrencyError`.
- Final persisted stream contains only committed events.
- Final stream version and positions match expected deterministic values.

## Evidence Contract

- Proof claims must reference real test execution.
- No fabricated logs, outputs, or synthetic assertions are permitted.
- Documentation commands must be runnable and consistent with repository files.

## Deferred Scope Contract

The following remain deferred and must not be implemented by Feature 3:

- ComplianceRecord
- AuditLedger
- projections/read models beyond existing interim baseline
- MCP interfaces
- Streamlit
- LangGraph
- upcasting implementation
- integrity subsystem/dashboard
