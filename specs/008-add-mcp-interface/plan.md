# Implementation Plan: MCP Server & Tool/Resource Interface

**Branch**: `008-add-mcp-interface` | **Date**: 2026-03-25 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/008-add-mcp-interface/spec.md`

## Summary

Feature 8 exposes the event-sourced Ledger as enterprise MCP infrastructure with:

1. command-side MCP tools mapped to real command handlers and event appends,
2. query-side MCP resources with projection-first loading and explicit direct-stream exceptions,
3. LLM-safe interface contracts (precondition-rich tool descriptions and typed structured errors), and
4. an MCP-only lifecycle test proving the full loan flow can be executed without direct internal shortcuts.

This plan preserves event truth, CQRS boundaries, and traceability metadata while deferring UI/dashboard orchestration work.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `asyncpg`, `pydantic`, existing command handlers/aggregates/projections modules  
**Storage**: PostgreSQL (`events`, `event_streams`, `outbox`, projection tables, checkpoint table)  
**Testing**: `pytest`, `pytest-asyncio` with real PostgreSQL integration coverage  
**Target Platform**: Linux/Windows/macOS development and CI runners with PostgreSQL  
**Project Type**: Single backend service/library project  
**Performance Goals**: Projection-backed reads for scalable resource access; deterministic command lifecycle through real event appends  
**Constraints**: No Streamlit, no LangGraph UI wiring, no bonus what-if/regulatory packaging, no fabricated MCP results  
**Scale/Scope**: MCP interface quality, command/query separation, typed errors, and lifecycle integration only

## Baseline Architecture Review (Pre-Design)

- Event sourcing core exists in `src/event_store.py` with append-only immutability, atomic multi-stream appends, trace metadata normalization, and projection checkpoint helpers.
- Command-side business logic exists in `src/commands/handlers.py` and aggregates (`LoanApplication`, `AgentSession`, `ComplianceRecord`, `AuditLedger`), enforcing invariants on replay-derived state.
- Projection read models exist in `src/projections/*` and are processed by `ProjectionDaemon`, enabling projection-first query surfaces.
- Traceability is already persisted via `correlation_id` and `causation_id` in event metadata and projection last-\* fields.
- Existing command handlers cover submission, credit analysis completion, compliance workflows, and audit workflows. Session context load exists as a domain event type but lacks a dedicated handler, which must be added as narrowly scoped support for MCP `start_agent_session`.

## MCP Interface Design

### Server module structure

- `src/mcp/server.py`
  - MCP server facade and registration bootstrap
  - wires tool registry + resource registry
  - dependency injection for `EventStore`, projections access, and integrity services
- `src/mcp/tools.py`
  - tool definitions, request schemas, success schemas, typed error mappings
  - tool execution adapters that call real command handlers
- `src/mcp/resources.py`
  - resource URI parsing and fetch handlers
  - projection-first loaders and justified direct-stream exception loaders

### Required tool surface

- `submit_application`
- `record_credit_analysis`
- `record_fraud_screening`
- `record_compliance_check`
- `generate_decision`
- `record_human_review`
- `start_agent_session`
- `run_integrity_check`

### Required resource surface

- `ledger://applications/{id}`
- `ledger://applications/{id}/compliance`
- `ledger://applications/{id}/audit-trail`
- `ledger://agents/{id}/performance`
- `ledger://agents/{id}/sessions/{session_id}`
- `ledger://ledger/health`

## Tool Schema and Error Design

### Request/response contract approach

- Request schemas are explicit, typed, and validated at MCP boundary.
- Success payloads are structured and stable, including stream IDs, appended event counts, stream versions, and trace metadata where relevant.
- Domain validation remains authoritative in command handlers/aggregates.

### Typed structured error model

Planned canonical error envelope:

- `error_type` (enum-like machine identifier)
- `error_code` (stable tool/resource-specific code)
- `message` (human-readable summary)
- `details` (typed dictionary for contextual fields)
- `suggested_action` (nullable remediation guidance)
- `retryable` (boolean)

Error categories:

- `validation_error`
- `precondition_failed`
- `domain_rejection`
- `not_found`
- `conflict`
- `infrastructure_error`

## Resource Loading Strategy

### Projection-first resources

- `ledger://applications/{id}` -> `application_summary_projection`
- `ledger://applications/{id}/compliance` -> `compliance_audit_projection` + compliance-focused projection fields
- `ledger://agents/{id}/performance` -> `agent_performance_projection`
- `ledger://ledger/health` -> projection checkpoints + max global position lag snapshot

### Justified direct-stream exceptions

- `ledger://applications/{id}/audit-trail` -> direct event stream reads from `audit:{audit_ledger_id}` and linked history
- `ledger://agents/{id}/sessions/{session_id}` -> direct `agent-session:{session_id}` replay/resource representation

Direct-stream access remains exception-scoped and documented; projections remain non-authoritative but preferred for scale.

## Preconditions for LLM-Facing Tool Consumption

Each tool definition will expose:

- concise purpose
- explicit required prior lifecycle states
- required identifiers and payload fields
- common failure preconditions and recommended next tool/action

Preconditions are descriptive metadata for LLM planning, while enforcement remains in domain logic.

## MCP-Only Lifecycle Integration Path

Target end-to-end MCP flow (no direct internal shortcuts):

1. `start_agent_session`
2. `submit_application`
3. `record_credit_analysis`
4. `record_fraud_screening`
5. `record_compliance_check`
6. `generate_decision`
7. `record_human_review`
8. `run_integrity_check`
9. query resources for application/compliance/audit/session/health verification

Lifecycle test asserts persisted events, projection-backed reads, direct-stream exception reads, and typed error behavior.

## Testing Strategy

### Unit tests

- MCP tool request validation (required fields, type constraints, malformed payloads)
- typed structured error mapping for validation, precondition, domain, and infrastructure failures
- tool precondition documentation presence/shape checks
- resource URI parsing and dispatch checks

### Integration tests (real PostgreSQL-backed)

- MCP tool calls append real events through real handlers/event store
- projection-backed resources return persisted projection state after daemon processing
- exception resources (`audit-trail`, `session`) load from direct streams only
- structured errors surface correctly under invalid lifecycle order and missing entities
- `tests/test_mcp_lifecycle.py` drives complete loan lifecycle using MCP-only operations

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Event store remains sole command truth; MCP does not introduce alternate state authority.
- [x] **No Fake Execution**: MCP outputs are derived from actual command execution, persisted events, projections, and direct-stream exceptions only.
- [x] **Domain Logic Enforcement**: Business invariants remain in aggregates/handlers; MCP layer is transport/interface orchestration.
- [x] **Structure & Submission Fidelity**: Scope constrained to MCP server/tools/resources and lifecycle tests.
- [x] **CQRS Discipline**: Tools on command side, resources on query side, projection-first reads with explicit justified exceptions.
- [x] **Real Testing**: Plan includes unit and PostgreSQL-backed integration testing via real execution paths.
- [x] **Honest Presentation**: No dashboard/UI orchestration introduced in this feature.
- [x] **History-Preserving Evolution**: No historical rewrite strategy introduced; existing immutable event guarantees preserved.
- [x] **Tradeoff Rule**: Correctness and traceability are prioritized over convenience and shortcut interfaces.

## Project Structure

### Documentation (this feature)

```text
specs/008-add-mcp-interface/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── mcp-interface-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── mcp/
│   ├── server.py
│   ├── tools.py
│   └── resources.py
├── commands/
│   ├── handlers.py
│   └── models.py
├── projections/
│   ├── application_summary.py
│   ├── agent_performance.py
│   ├── compliance_audit.py
│   └── daemon.py
└── event_store.py

tests/
├── test_mcp_lifecycle.py
├── integration/
│   └── [mcp integration tests]
└── unit/
    └── [mcp unit tests]
```

**Structure Decision**: Use current single-project backend layout and add a focused `src/mcp` interface layer with narrowly scoped command support updates where required.

## Post-Design Constitution Re-check

- [x] Event truth remains primary and immutable.
- [x] MCP interface remains real-execution only (no fabrication).
- [x] CQRS command/query separation is explicit in tool/resource design.
- [x] Scope discipline is maintained (no Streamlit/LangGraph/bonus packaging work).

## Complexity Tracking

No constitution violations requiring exception handling.

## Final Validation Evidence

Focused MCP unit validation command:

- `uv run pytest tests/unit/test_mcp_server.py tests/unit/test_mcp_tools_schema.py tests/unit/test_mcp_tools_preconditions.py tests/unit/test_mcp_tools_errors.py tests/unit/test_mcp_resources_routing.py tests/unit/test_mcp_resources_schema.py tests/unit/test_mcp_tools_precondition_docs.py tests/unit/test_mcp_error_contract.py -q`
- Result: `13 passed`

Focused MCP integration + lifecycle validation command:

- `uv run pytest tests/integration/test_mcp_server_registration_integration.py tests/integration/test_mcp_tools_execution_integration.py tests/integration/test_mcp_tools_error_integration.py tests/integration/test_mcp_resources_projection_integration.py tests/integration/test_mcp_resources_stream_exceptions_integration.py tests/integration/test_mcp_resources_lag_behavior_integration.py tests/integration/test_mcp_failure_reasoning_integration.py tests/integration/test_mcp_error_retryability_integration.py tests/test_mcp_lifecycle.py -q`
- Result: `10 passed`

Final constitution re-check:

- [x] Event store remains authoritative truth for all MCP tool writes.
- [x] MCP resource policy is projection-first with explicit stream exceptions only.
- [x] Structured typed error envelopes are present for validation/domain/not-found/infrastructure classes.
- [x] Full lifecycle can be executed through MCP-only operations.
- [x] Deferred scope remains deferred (no Streamlit/LangGraph/bonus packaging implementation).
