# Implementation Plan: LangGraph Agent Execution Layer

**Branch**: `010-langgraph-agent-layer` | **Date**: 2026-03-25 | **Spec**: specs/010-langgraph-agent-layer/spec.md
**Input**: Feature specification from `/specs/010-langgraph-agent-layer/spec.md`

## Summary

Build a real LangGraph-backed execution layer that orchestrates underwriting stages through existing MCP tools/resources, keeps persisted events as source of truth, supports safe recovery/resume via Gas Town reconstruction, and routes dashboard workflow execution through this runtime path (not placeholder sequencing).

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: langgraph, langchain-core, OpenAI-compatible chat integration (provider adapter), pydantic, existing project MCP/EventStore stack  
**Storage**: PostgreSQL-backed event store with projection tables/read models  
**Testing**: pytest (unit + integration)  
**Target Platform**: Local/dev and CI on Windows/Linux, backend runtime in Python process
**Project Type**: Backend service modules + Streamlit presentation trigger  
**Performance Goals**: Execute one application workflow with deterministic stage progression and bounded latency per stage; no fabricated completion under failure  
**Constraints**: MCP is required command/query boundary; event store is authoritative; dashboard is non-authoritative; no domain-rule migration into graph or prompts  
**Scale/Scope**: Single-application execution/resume paths for playground and integration tests; production-scale hardening out of scope for this feature

## Constitution Check (Pre-Design Gate)

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Graph runtime is orchestration-only; persisted events remain sole business truth.
- [x] **No Fake Execution**: Node outcomes are derived from real MCP calls and persisted effects; failures surface explicitly.
- [x] **Domain Logic Enforcement**: Domain invariants remain in aggregate/command handler path behind MCP tools.
- [x] **Structure & Submission Fidelity**: Feature artifacts are generated in required specs directory and planned source locations.
- [x] **CQRS Discipline**: Reads use resources/projections; writes use tools/events; projections never become authoritative.
- [x] **Real Testing**: Plan includes unit + persistence-backed integration including resume/failure behavior.
- [x] **Honest Presentation**: Dashboard triggers runtime and displays backend results only.
- [x] **History-Preserving Evolution**: No event rewrite; reconstruction/resume uses durable event history.
- [x] **Tradeoff Rule**: Correctness/traceability preferred over convenience (e.g., safe-stop instead of optimistic continuation).

## Project Structure

### Documentation (this feature)

```text
specs/010-langgraph-agent-layer/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── agent-execution-interface-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── agents/
│   ├── __init__.py
│   ├── state.py
│   ├── mcp_adapter.py
│   ├── llm_client.py
│   ├── nodes.py
│   ├── graph.py
│   └── runtime.py
├── dashboard/
│   ├── data_access.py
│   └── streamlit_app.py
├── integrity/
│   └── gas_town.py
└── mcp/
    ├── tools.py
    └── resources.py

tests/
├── unit/
│   ├── test_agents_state.py
│   ├── test_agents_nodes.py
│   └── test_agents_graph.py
└── integration/
    ├── test_agents_execution_integration.py
    ├── test_agents_resume_integration.py
    └── test_dashboard_agents_integration.py
```

**Structure Decision**: Single Python project structure with a new `src/agents` orchestration package. Dashboard keeps presentation concerns; MCP/integrity modules remain authoritative system interfaces.

## Phase 0: Research Outcomes

Research completed in [research.md](research.md) and all earlier clarifications are resolved:

1. Stage-based graph nodes (credit/fraud/compliance/orchestrator) over MCP adapter.
2. LLM usage bounded to orchestration reasoning with provider abstraction.
3. Failure behavior is safe-stop first with explicit reconciliation statuses.
4. Resume is gated by `reconstruct_agent_context()` status.
5. Dashboard action path must invoke runtime graph entrypoint.
6. Test strategy is deterministic unit + persistence-backed integration.

## Phase 1: Design Artifacts

- Data model: [data-model.md](data-model.md)
- Interface contract: [contracts/agent-execution-interface-contract.md](contracts/agent-execution-interface-contract.md)
- Validation and execution guide: [quickstart.md](quickstart.md)

## Architecture and Flow

1. `dashboard` triggers `agents.runtime` execution (`start` or `resume`).
2. Runtime initializes graph state and MCP/LLM adapters.
3. Graph executes stage nodes:
   - stage reads required resources
   - LLM may propose bounded orchestration decisions
   - node executes MCP tool for domain mutation
   - node records structured stage result in runtime state
4. On interruption/failure/low-confidence:
   - runtime returns explicit stop/reconciliation response
   - no optimistic completion emitted
5. On resume:
   - runtime calls `reconstruct_agent_context()`
   - continues only for `READY_TO_CONTINUE`
   - blocks with explicit status for `NEEDS_RECONCILIATION`

## LLM Integration Boundaries

- LLM responsibilities:
  - assess next safe stage
  - summarize stage evidence
  - emit confidence signals
- LLM non-responsibilities:
  - enforcing domain invariants
  - mutating data directly
  - declaring authoritative workflow completion
- Enforcement mechanism:
  - all writes flow through MCP tools
  - handler/aggregate validation remains final authority

## Testing Strategy

- Unit:
  - graph transition correctness
  - node-level stop/reconcile behavior
  - LLM confidence gating and fallback behavior
  - MCP adapter envelope handling
- Integration:
  - full execution path with persisted event verification
  - interruption then safe resume via Gas Town reconstruction
  - dashboard invocation routes to graph runtime path
  - failure propagation remains explicit and non-fabricated

## Constitution Check (Post-Design Re-check)

- [x] Event store remains sole truth source.
- [x] Graph and dashboard are non-authoritative and honesty-preserving.
- [x] Domain logic enforcement remains in existing command/aggregate path.
- [x] CQRS boundaries and projection usage remain intact.
- [x] Real execution and recovery testing are explicitly planned.
- [x] No constitutional violations require exceptions.

## Implementation Verification Notes

- Scope discipline verified: no bonus what-if or regulatory packaging work was introduced.
- Runtime guardrails verified: graph nodes execute MCP operations only; no direct event-store writes from orchestration nodes.
- Test evidence recorded in quickstart (`12` unit tests passed, `5` integration tests passed for this feature slice).

## Complexity Tracking

No constitution violations or exceptional complexity waivers required.
