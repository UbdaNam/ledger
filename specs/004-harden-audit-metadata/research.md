# Research: Foundation Hardening & Audit Metadata

## Decision 1: Handler-bound metadata ingress and event-level propagation

- **Decision**: Treat command handlers as metadata ingress points and stamp each emitted event with normalized `correlation_id` and `causation_id` before append.
- **Rationale**: Handlers already orchestrate real append paths and can enforce consistency for single-stream and atomic dual-stream operations without schema changes.
- **Alternatives considered**:
  - EventStore-generated metadata only: rejected because it cannot preserve upstream causal context.
  - Aggregate-generated metadata: rejected because trace context is application/orchestration concern, not domain rule.
  - Stream metadata only: rejected because traceability must be event-level.

## Decision 2: Keep persistence schema unchanged, enforce metadata contract in models/handlers

- **Decision**: Continue using existing JSONB `metadata` column and refine event-model/validation paths as needed for required trace keys.
- **Rationale**: Existing persisted event path already supports metadata; hardening should be narrow and backward-compatible.
- **Alternatives considered**:
  - Add new DB columns for trace IDs: rejected as unnecessary expansion for current hardening scope.
  - New trace table: rejected as out-of-scope complexity.

## Decision 3: AgentSession model-version context is replay-derived and guard-enforced

- **Decision**: `AgentSession` tracks explicit model-version context when context is loaded, and completion guards validate model-version assumptions.
- **Rationale**: This keeps rule enforcement in domain logic and makes assumptions explicit for correctness under evolving model behavior.
- **Alternatives considered**:
  - No model-version guard: rejected because it permits ambiguous completion flows.
  - Strictly reject all legacy events missing model version: rejected to preserve backward compatibility.

## Decision 4: Lifecycle readability via explicit/derived state semantics

- **Decision**: Refine aggregate lifecycle/state representation for clarity (explicit fields and/or derived phase helpers) without introducing new aggregates or event types.
- **Rationale**: Improves maintainability and guard readability while preserving current event-sourced baseline.
- **Alternatives considered**:
  - Full lifecycle enum refactor with event schema changes: rejected as too broad for a hardening pass.
  - Keep current state untouched: rejected because requirement asks for clearer lifecycle tracking.

## Decision 5: Concurrency loser handling is reload → replay → re-evaluate (no blind retry)

- **Decision**: Define and test loser-side flow to reload latest history, replay aggregates, and re-evaluate command validity before any follow-up action.
- **Rationale**: Blind retries under contention can violate domain invariants; re-evaluation aligns with event truth.
- **Alternatives considered**:
  - Blind retry with incremented expected version: rejected due to correctness risk.
  - Unlimited retry loop: rejected due to contention amplification and non-determinism.

## Decision 6: Test strategy balances unit rule coverage and real integration evidence

- **Decision**: Add unit tests for model-version and lifecycle guards, plus integration tests that verify persisted metadata and loser-side re-evaluation behavior using real EventStore paths.
- **Rationale**: Constitution requires real execution evidence for correctness claims, while unit tests keep guard semantics precise and fast.
- **Alternatives considered**:
  - Unit-only tests for hardening: rejected because persistence metadata claims require integration verification.
  - Integration-only tests: rejected because guard edge cases become harder to isolate.

## Clarification Status

All planning unknowns are resolved:

- Metadata ingress/propagation path: handler-driven and event-level.
- Stored metadata path: existing JSONB metadata field.
- Session model-version behavior: explicit tracking and guard enforcement.
- Lifecycle refinement approach: additive clarity, minimal scope.
- Concurrency loser behavior: explicit re-evaluate flow, no blind retry.
