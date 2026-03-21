# Research: Minimum Domain Slice

## Decision 1: Reuse Feature 1 EventStore as the only persistence boundary

- **Decision**: Domain handlers call the existing EventStore APIs (`load_stream`, `append`) rather than introducing alternate data access layers.
- **Rationale**: Preserves source-of-truth discipline and minimizes persistence branching.
- **Alternatives considered**:
  - Direct SQL from handlers: risks bypassing event-store invariants.
  - New repository layer in Feature 2: unnecessary abstraction for minimum slice.

## Decision 2: Explicit replay/apply aggregate pattern

- **Decision**: Implement aggregates with explicit replay from ordered events and event-specific apply methods.
- **Rationale**: Keeps business rules in domain logic and supports deterministic state reconstruction.
- **Alternatives considered**:
  - Mutable snapshot-first state model: violates event-sourced truth-first intent.
  - Generic reflective event dispatch: harder to reason about for minimum slice.

## Decision 3: Minimum event catalog for Feature 2

- **Decision**: Restrict catalog to four events:
  - `loan.application_submitted`
  - `loan.credit_analysis_completed`
  - `agent.session_context_loaded`
  - `agent.credit_analysis_completed`
- **Rationale**: Smallest viable domain language for required handlers and replay flows.
- **Alternatives considered**:
  - Broader event taxonomy (compliance/audit projections): out of interim scope.

## Decision 4: Keep handlers thin and deterministic

- **Decision**: Handler algorithm is fixed: load history -> replay -> validate -> emit -> append.
- **Rationale**: Enforces domain-rules-in-domain and prevents orchestration/transport logic leakage.
- **Alternatives considered**:
  - Handler embeds ad-hoc state mutation logic: rule duplication and drift risk.

## Decision 5: Context-first validation in AgentSession

- **Decision**: `handle_credit_analysis_completed` requires replayed session context-loaded signal before completion acceptance.
- **Rationale**: Required business rule and auditability guard for agent workflows.
- **Alternatives considered**:
  - Trust caller-provided context flag: allows fake execution and bypasses history.

## Decision 6: Unit + real integration test split

- **Decision**: Use pure unit tests for aggregate transitions and real PostgreSQL integration tests for command flow persistence.
- **Rationale**: Fast deterministic rule testing plus proof of real persistence behavior.
- **Alternatives considered**:
  - Mock-only tests: insufficient for event-store correctness claims.

## Clarification Status

All planning unknowns resolved for Feature 2:

- Replay strategy: explicit apply methods on ordered persisted events.
- Handler transaction model: append through real EventStore with expected versions.
- Scope boundary: strict minimum domain slice, defer compliance/audit/projections/orchestration.
