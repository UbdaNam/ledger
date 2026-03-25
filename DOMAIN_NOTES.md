# DOMAIN NOTES

## 1. Event-Driven Architecture vs Event Sourcing

Event-Driven Architecture (EDA) and Event Sourcing (ES) are related but fundamentally different patterns.

### Event-Driven Architecture (EDA)

- Focuses on communication between services via events
- Events represent notifications of change
- Systems react to events but typically maintain state separately

### Event Sourcing (ES)

- Treats events as the source of truth
- State is reconstructed entirely from event history
- Events represent facts, not just messages

### Application in This System

This system implements Event Sourcing, not just EDA.

Instead of storing mutable state like:

`loan.status = "approved"`

We store a sequence of events:

`ApplicationSubmitted → CreditAnalysisCompleted`

The system derives state through event replay, ensuring:

- full auditability
- deterministic reconstruction
- no hidden state mutations

## 2. Aggregate Boundaries (Consistency-Based Reasoning)

Aggregate boundaries are consistency boundaries, not structural groupings.

### Aggregates in This System

- `LoanApplication`
- `AgentSession`
- `ComplianceRecord`
- `AuditLedger`

### Design Reasoning

Each aggregate enforces its own internal invariants:

#### `LoanApplication`

- ensures valid lifecycle transitions (e.g., submission → analysis)

#### `AgentSession`

- ensures context is loaded before analysis completion

### Critical Insight

These aggregates are:

- separate for modularity
- coordinated for consistency

Cross-aggregate consistency is enforced through:

- `append_to_streams_atomic(...)`

This ensures:

- no partial updates
- no inconsistent cross-stream state

### Conclusion

Aggregate boundaries are defined by:

- what must be consistent together
- what can evolve independently
- what must be transactionally guaranteed

## 3. Concurrency Control (Exact Sequence)

The system uses optimistic concurrency control.

### Conflict Sequence

Two concurrent operations read:

- `expected_version = N`

Both attempt:

- `append(event, expected_version=N)`

First operation:

- succeeds
- stream version becomes `N + 1`

Second operation:

- detects version mismatch
- raises `OptimisticConcurrencyError`

Transaction aborts:

- no event is written
- no partial state occurs

### Guarantee

- exactly one write succeeds
- no silent overwrites
- no lost updates

## 4. Projection Lag (System Behavior)

Projection lag occurs when read models fall behind the event store.

### Important Distinction

The system does NOT eliminate lag.
It manages it explicitly.

### System Strategy

- write-side logic relies only on the event store
- projections are used only for read optimization
- business decisions never depend on projections

### Result

- stale reads are acceptable
- correctness is preserved
- eventual consistency is safely handled

## 5. Upcasting (Schema Evolution)

Upcasting enables compatibility with older event schemas.

### Example

Old event:

```json
{
  "decision": "approved"
}
```

New schema requires:

```json
{
  "decision": "approved",
  "risk_level": "low"
}
```

### Upcaster Example

```python
def upcast_v1_to_v2(event):
    if "risk_level" not in event.payload:
        event.payload["risk_level"] = infer_risk(event.payload["decision"])
    return event
```

### Key Properties

- field-level transformation
- deterministic behavior
- preserves original meaning

### Purpose

- backward compatibility
- safe schema evolution
- no data loss

## 6. Distributed Projection Coordination

When multiple workers process projections, coordination becomes critical.

### Failure Mode

Duplicate processing:

- multiple workers process the same event
- results in inconsistent or duplicated read models

### Required Protections

- idempotency (process each event once)
- checkpointing (track last processed event)
- coordination (avoid race conditions)

### Outcome

Without these protections:

- projections become unreliable
- system state diverges from event source

## 7. Current Implementation Scope

### Implemented

- PostgreSQL-backed Event Store
- optimistic concurrency control
- cross-stream atomic append
- event trace metadata hardening (`correlation_id`, `causation_id`) on persisted command-flow events
- `LoanApplication` aggregate
- `AgentSession` aggregate
- explicit `AgentSession` `context_model_version` tracking with guarded completion checks
- clearer aggregate lifecycle readability via derived lifecycle phases
- `ComplianceRecord` aggregate with explicit compliance lifecycle/readiness guards
- `AuditLedger` aggregate with causal trace-link invariants and replayable link chain state
- compliance/audit command models and handlers through real EventStore append paths
- compliance/audit replay + traceability integration verification
- CQRS projections/read models with checkpointed projection daemon
- MCP server with command-side tool adapters and query-side resources
- command handlers
- real integration tests
- concurrency proof test
- loser-side concurrency handling documented/tested as reload → replay → re-evaluate (no blind retry)

### Not Yet Implemented (Deferred)

- bonus packaging workflows

## 8. Key Architectural Principles

- Event Store is the single source of truth
- all state is derived from event replay
- aggregates enforce domain invariants
- handlers remain thin orchestration layers
- handlers propagate trace metadata through real EventStore append paths
- guarded completion flows require explicit model-version compatibility when context is versioned
- no fake execution or simulated persistence
- correctness is prioritized over performance

## 9. Summary

This system demonstrates a correct implementation of:

- event sourcing over event-driven messaging
- consistency-driven aggregate boundaries
- optimistic concurrency control
- atomic cross-stream coordination

The current implementation provides a strong foundation for extending into:

- projections
- distributed processing
- full enterprise audit infrastructure

## 11. Compliance Record & Audit Ledger (Implemented in Feature 4)

### ComplianceRecord

- Event-sourced aggregate keyed by application context.
- Tracks check outcomes and explicit lifecycle states (`uninitialized`, `initialized`,
  `checks_recorded`, `blocked`, `ready`).
- Readiness progression is guarded by domain invariants (no readiness without
  required checks; no readiness with failing checks).

### AuditLedger

- Event-sourced aggregate keyed by ledger context.
- Captures replayable audit entries and explicit link-chain extensions.
- Enforces non-orphan rules: audit entries require explicit trace context
  (`correlation_id`/`causation_id`) or concrete stream/event linkage.

### Handler and Traceability Behavior

- Compliance and audit handlers follow load → replay → decide → append via the
  real PostgreSQL-backed EventStore path.
- Trace metadata is preserved across related compliance/audit streams, enabling
  coherent cross-stream causality inspection.

### Scope Discipline Confirmation

Feature 4 remains write-side governance work only at its original delivery stage.
Deferred components at that stage were later implemented incrementally in
subsequent features.

## 12. CQRS Read Models & Projection Daemon (Implemented in Feature 5)

### Read-side projections

- `ApplicationSummaryProjection`: current application read state derived from
  persisted loan/compliance events.
- `AgentPerformanceProjection`: session-level context/completion metrics derived
  from persisted session events.
- `ComplianceAuditProjection`: compliance/audit-facing read rows derived from
  persisted compliance and audit events.

### Daemon and checkpoints

- Projection daemon processes persisted events in ascending `global_position`.
- Progress is stored in `projection_checkpoints` per projection.
- Resume behavior is checkpoint-based and restart-safe.
- Rebuild flow resets read tables/checkpoints and replays history deterministically.

### CQRS correctness boundary

- Event store remains source of truth.
- Projections are non-authoritative and may lag.
- Lag is explicit read-side operational metadata.
- Write-side command correctness is independent of projection freshness.

### Scope Discipline Confirmation

Feature 5 remains read-side projection and operational-readiness work only.
Deferred components at that stage were MCP, Streamlit, LangGraph,
upcasting framework implementation, and integrity subsystem; these were
addressed later by Features 6, 8, 9, and 10.

## 10. Foundation Hardening & Audit Metadata (Implemented in Feature 3.1)

### Event Metadata Traceability

- Newly appended command-flow events now carry explicit trace metadata:
  - `correlation_id`
  - `causation_id`
- Handlers act as metadata ingress points and propagate trace metadata through real
  EventStore append paths.
- EventStore persistence path normalizes metadata so trace fields are consistently
  present in persisted event history.

### AgentSession Model-Version Guards

- `AgentSession` now tracks `context_model_version` when session context is loaded.
- Completion guard behavior enforces model-version assumptions:
  - rejects missing expected model version when guarded context exists
  - rejects mismatched model versions
  - prevents ambiguous guarded completion flows

### Lifecycle/State Clarity

- Lifecycle readability was refined without adding new aggregates or event types:
  - `LoanApplication.lifecycle_phase` (`initialized`, `submitted`, `credit_analysis_completed`)
  - `AgentSession.lifecycle_phase` (`initialized`, `context_loaded`, `credit_analysis_completed`)
- Existing event-driven invariants and replay semantics remain unchanged.

### Concurrency Loser Correctness Path

- For optimistic concurrency loser outcomes in completion flow, behavior is explicit:
  - reload latest history
  - replay aggregate state
  - re-evaluate decision validity
- Blind retry append is not performed.

### Scope Discipline Confirmation

Feature 3.1 remains a hardening pass only and does not itself implement
deferred final-scope components (ComplianceRecord, AuditLedger, projections,
MCP, Streamlit, LangGraph, upcasting implementation, integrity subsystem).

## 13. Upcasting, Integrity & Gas Town Recovery (Implemented in Feature 6)

### Upcasting compatibility

- EventStore read paths apply deterministic load-time upcasting for supported legacy versions.
- Persisted rows remain immutable; upcasted shapes are returned in-memory only.
- Raw-load helpers are available for immutability verification and audit comparisons.

### Integrity chain

- SHA-256 link-chain verification is implemented over canonical persisted event material.
- Verification reports explicit first failing global position and expected vs actual hash on failure.
- Controlled tamper tests validate detection behavior against real PostgreSQL-backed history.

### Gas Town crash recovery

- `reconstruct_agent_context()` rebuilds context from persisted `AgentSession` event history only.
- Older history is summarized while recent critical events are preserved verbatim.
- Recovery status is explicit:
  - `READY_TO_CONTINUE` for safe continuation boundaries
  - `NEEDS_RECONCILIATION` for partial/incomplete lifecycle states

### Scope discipline confirmation

Feature 6 implemented core upcasting/integrity/recovery capabilities only.
Subsequent work added MCP interface coverage (Feature 8), Streamlit/dashboard UI
(Feature 9), and LangGraph orchestration wiring (Feature 10). Deferred components
remain: bonus packaging workflows.

## 14. LangGraph Agent Execution Layer (Implemented in Feature 10)

### Runtime orchestration boundary

- `src/agents/runtime.py` coordinates execution and resume through MCP interfaces.
- Graph state in `src/agents/state.py` is transient and non-authoritative.
- Domain truth remains persisted events and projection-backed reads.

### Stage execution and LLM boundaries

- Stage nodes in `src/agents/nodes.py` execute MCP-backed operations only.
- LLM usage is bounded to orchestration reasoning (`src/agents/llm_client.py`).
- Business-rule enforcement remains in handlers/aggregates.

### Recovery and safety

- Resume behavior is gated by `reconstruct_agent_context()`.
- `NEEDS_RECONCILIATION` sessions do not continue and return explicit stop status.
- No fake completion is emitted for unsafe or failed execution paths.

### Dashboard integration

- Dashboard workflow actions route to agent runtime entrypoints.
- Dashboard remains presentation-only and renders persisted/typed backend outcomes.
