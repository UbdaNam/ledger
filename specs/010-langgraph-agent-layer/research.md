# Phase 0 Research — LangGraph Agent Execution Layer

## Decision 1: Introduce a dedicated agent orchestration package under `src/agents/`

- Decision: Add an orchestration package (`graph`, `state`, `nodes`, optional `runtime`) that coordinates workflow execution while delegating all writes/reads to existing MCP interfaces.
- Rationale: Keeps orchestration concerns separated from domain and UI layers, and preserves existing backend enforcement boundaries.
- Alternatives considered:
  - Extend Streamlit dashboard adapter for orchestration (rejected: would make UI orchestration-heavy and violate presentation-only intent).
  - Add orchestration logic directly into MCP tool handlers (rejected: blends coordination with domain mutation and complicates handler responsibilities).

## Decision 2: Use MCP-first action/read adapter inside graph nodes

- Decision: Graph nodes call a thin adapter wrapping `LedgerMCPServer.call_tool()` and `LedgerMCPServer.read_resource()`.
- Rationale: Preserves command/query boundaries, typed errors, and existing persistence semantics.
- Alternatives considered:
  - Direct command-handler calls from nodes (rejected: bypasses MCP contract and weakens observability consistency).
  - Direct EventStore reads/writes from nodes (rejected: violates stated interface boundaries and increases coupling).

## Decision 3: Define node responsibilities by workflow stage

- Decision: Define stage-oriented nodes for `credit`, `fraud`, `compliance`, and `orchestrator` (decision/finalization), plus graph entry/exit control.
- Rationale: Matches required business workflow slices while keeping node behavior narrow and testable.
- Alternatives considered:
  - One monolithic node with prompt-driven branching (rejected: hard to reason about, test, and recover safely).
  - Over-fragmented micro-nodes for every tool call (rejected: orchestration overhead without clear value).

## Decision 4: Keep graph state transient and non-authoritative

- Decision: Track execution context (`application_id`, `session_id`, current stage, staged MCP results, confidence notes, and stop/reconcile flags) only in runtime graph state.
- Rationale: Graph state supports control flow but does not replace persisted truth.
- Alternatives considered:
  - Persist graph-internal state as authoritative process record (rejected: creates second source of truth).
  - Stateless orchestration with no in-memory context (rejected: impractical for safe branching and failure handling).

## Decision 5: LLM is bounded to reasoning/orchestration, not domain enforcement

- Decision: Use LLM for bounded tasks (e.g., selecting next safe stage, summarizing evidence, confidence signaling), while domain validity remains enforced by command handlers and aggregate rules.
- Rationale: Satisfies “agentic” behavior without moving business truth into prompts.
- Alternatives considered:
  - Deterministic non-LLM orchestration only (rejected: does not meet explicit LLM-backed requirement).
  - LLM-generated business decisions as truth (rejected: violates constitution and audit constraints).

## Decision 6: Provider integration strategy is pluggable with explicit defaults

- Decision: Define an LLM client abstraction used by nodes. Support provider configuration via environment variables; default expected provider path is OpenAI-compatible chat model integration for local/dev and CI opt-out testing.
- Rationale: Enables real LLM-backed execution in runtime while preserving deterministic testability via fake/stub client.
- Alternatives considered:
  - Hard-code one provider SDK in node logic (rejected: brittle and hard to test).
  - No runtime model wiring in plan (rejected: insufficient to satisfy LLM integration requirements).

## Decision 7: Failure policy is explicit, typed, and safe-stop first

- Decision: On infra/tool/read failures or low-confidence orchestration, graph transitions to explicit stop states with reconciliation guidance; never fabricates completion.
- Rationale: Aligns with no-fake-execution and recovery safety goals.
- Alternatives considered:
  - Auto-retry indefinitely (rejected: can hide persistent faults and risk inconsistent operator expectations).
  - Soft-fail and mark success for UX continuity (rejected: unconstitutional fake execution).

## Decision 8: Resume behavior uses Gas Town reconstruction as entry gate

- Decision: Before resume, call `reconstruct_agent_context()` and classify status:
  - `READY_TO_CONTINUE` → continue from remaining stage(s)
  - `NEEDS_RECONCILIATION` → stop and return explicit reconciliation-required response
- Rationale: Uses persisted history reconstruction exactly as required and prevents unsafe continuation.
- Alternatives considered:
  - Resume from cached in-memory context (rejected: non-durable and unsafe across interruptions).
  - Ignore reconstruction status and continue heuristically (rejected: can fabricate continuity).

## Decision 9: Dashboard initiates graph through runtime adapter, not direct tool sequence

- Decision: Replace dashboard workflow trigger path with a real call into the agent runtime entrypoint (`execute`/`resume`) that internally uses the graph.
- Rationale: Ensures UI is a thin trigger/observer and not an orchestration engine.
- Alternatives considered:
  - Keep dashboard ordered tool sequence permanently (rejected: placeholder path, duplicates orchestration concern).

## Decision 10: Testing strategy combines deterministic unit tests and persistence-backed integration tests

- Decision:
  - Unit tests: node transitions, stop/reconcile policies, confidence boundaries, LLM prompt/tool contracts with fake MCP + fake LLM.
  - Integration tests: end-to-end execution against real EventStore/MCP, resume after interruption, dashboard invocation using real graph path.
- Rationale: Balances reliability and runtime realism per constitution.
- Alternatives considered:
  - Unit-only tests (rejected: weak confidence in real persistence path).
  - Full live-LLM integration in CI only (rejected: flaky/expensive baseline; use stubs for deterministic checks).

## Resolved Clarifications

- LangGraph workflow structure: resolved to stage-based nodes with explicit transitions.
- LLM/provider integration: resolved to pluggable client with OpenAI-compatible default and test stubs.
- Failure and low-confidence behavior: resolved to explicit stop/reconciliation paths.
- Resume behavior: resolved via `reconstruct_agent_context()` gating and persisted-history continuation only.
- Dashboard trigger strategy: resolved to runtime graph entrypoint integration.
- Test coverage: resolved across unit + persistence-backed integration with resume/failure verification.

## Phase 1 Alignment Sign-off Notes

- MCP tools/resources were revalidated against stage requirements and mapped into node responsibilities.
- Gas Town reconstruction (`READY_TO_CONTINUE` / `NEEDS_RECONCILIATION`) is confirmed as the only resume gate.
- Dashboard workflow replacement points were confirmed and updated to call agent runtime entrypoints.
- Projection/read availability constraints remain read-only inputs for orchestration decisions.
- State boundary remains explicit: persisted history is authoritative; graph runtime state is transient only.

## Verification Snapshot

- Unit validation: feature-focused suite passed (`12 passed`).
- Integration validation: feature-focused suite passed (`5 passed`).
- Scope validation: no bonus what-if or regulatory packaging artifacts introduced.
