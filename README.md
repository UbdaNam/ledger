# ledger

Agentic Event Store &amp; Enterprise Audit Infrastructure.

This repository currently delivers an interim, production-aligned backend baseline:

- Feature 1: PostgreSQL-backed append-only EventStore
- Feature 2: Minimum domain slice (`LoanApplication`, `AgentSession`) with command handlers
- Feature 3: Real DB-backed concurrency proof and submission-readiness artifacts
- Feature 4: Compliance and audit governance write-side (`ComplianceRecord`, `AuditLedger`) with replay and traceability verification
- Feature 5: CQRS read models (`ApplicationSummary`, `AgentPerformance`, `ComplianceAudit`) and checkpointed projection daemon with rebuild and lag verification
- Feature 6: Load-time upcasting, SHA-256 integrity verification, and Gas Town crash recovery from persisted session history
- Feature 8: MCP server interface with command-side tools, query-side resources, typed structured errors, and MCP-only lifecycle validation
- Feature 9: Streamlit playground dashboard for real backend controls, event feed visibility, and read-panel observability
- Feature 10: LangGraph agent execution runtime with MCP-backed stage orchestration, bounded LLM reasoning, and Gas Town-gated resume behavior

## Governance

Project governance is defined in [.specify/memory/constitution.md](.specify/memory/constitution.md).
All specifications, plans, and task breakdowns must satisfy the constitution before
implementation proceeds.

## Architecture at a glance

- Event truth: PostgreSQL event history (`events`, `event_streams`, `outbox`)
- Write model: event-sourced append/replay flow
- Concurrency: optimistic version checks with one-writer commit guarantees
- Atomicity: cross-stream append path for dual-stream domain operations
- Read side: projection tables fed from persisted events in global order
- Projection ops: checkpoint-safe daemon processing, lag visibility, and rebuild from history
- Resilience layer: deterministic load-time upcasting, tamper-evident audit chain verification, and persisted-history-only recovery classification

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL (reachable from your environment)
- `DATABASE_URL` set to a writable PostgreSQL database

Example:

- PowerShell: `$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/ledger_dev"`
- Bash: `export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/ledger_dev"`

## Project setup (uv)

Create and sync environment from `pyproject.toml`:

- `uv sync --all-groups`

Run Python commands through uv:

- `uv run python --version`
- `uv run pytest -q`

If dependencies change:

- edit `pyproject.toml`
- run `uv lock`
- run `uv sync --all-groups`

## Configuration

Required environment variable:

- `DATABASE_URL`

Optional LLM runtime variables (Feature 10 orchestration reasoning):

- `LEDGER_LLM_PROVIDER` (`disabled`, `openai-compatible`, or `openrouter`)
- OpenAI-compatible mode:
  - `LEDGER_LLM_ENDPOINT` (e.g. `https://api.openai.com/v1`)
  - `LEDGER_LLM_API_KEY`
  - `LEDGER_LLM_MODEL` (default: `gpt-4o-mini`)
- OpenRouter mode:
  - `OPENROUTER_API_KEY` (or fallback `LEDGER_LLM_API_KEY`)
  - `OPENROUTER_API_BASE` (optional, default: `https://openrouter.ai/api/v1`)
  - `LEDGER_LLM_MODEL` (default: `openrouter/auto`)
  - Optional headers: `OPENROUTER_HTTP_REFERER`, `OPENROUTER_X_TITLE`

The store reads `DATABASE_URL` from environment first, then `.env` fallback in tests.

## Schema application

Schema source is `src/schema.sql`.

You can apply it with PostgreSQL tooling, for example:

- `psql "$DATABASE_URL" -f src/schema.sql`

Tests also call schema application through `EventStore.apply_schema("src/schema.sql")`.

## Test strategy and commands

- Full suite:
  - `uv run pytest -q`
- Concurrency proof only:
  - `uv run pytest tests/test_concurrency.py -q`
- Feature 2 integration re-validation:
  - `uv run pytest tests/integration/test_command_handlers_integration.py -q`
- Feature 8 MCP-focused validation:
  - `uv run pytest tests/unit/test_mcp_server.py tests/unit/test_mcp_tools_schema.py tests/unit/test_mcp_tools_preconditions.py tests/unit/test_mcp_tools_errors.py tests/unit/test_mcp_resources_routing.py tests/unit/test_mcp_resources_schema.py tests/unit/test_mcp_tools_precondition_docs.py tests/unit/test_mcp_error_contract.py -q`
  - `uv run pytest tests/integration/test_mcp_server_registration_integration.py tests/integration/test_mcp_tools_execution_integration.py tests/integration/test_mcp_tools_error_integration.py tests/integration/test_mcp_resources_projection_integration.py tests/integration/test_mcp_resources_stream_exceptions_integration.py tests/integration/test_mcp_resources_lag_behavior_integration.py tests/integration/test_mcp_failure_reasoning_integration.py tests/integration/test_mcp_error_retryability_integration.py tests/test_mcp_lifecycle.py -q`
- Feature 10 agent-runtime validation:
  - `uv run pytest tests/unit/test_agents_state.py tests/unit/test_agents_graph.py tests/unit/test_agents_nodes.py tests/unit/test_agents_llm_boundaries.py tests/unit/test_agents_runtime_failures.py tests/unit/test_dashboard_agents_boundary.py -q`
  - `uv run pytest tests/integration/test_agents_execution_integration.py tests/integration/test_agents_resume_integration.py tests/integration/test_dashboard_agents_integration.py -q`

## MCP interface summary

Command-side tools:

- `submit_application`
- `record_credit_analysis`
- `record_fraud_screening`
- `record_compliance_check`
- `generate_decision`
- `record_human_review`
- `start_agent_session`
- `run_integrity_check`

Query-side resources:

- `ledger://applications/{id}`
- `ledger://applications/{id}/compliance`
- `ledger://applications/{id}/audit-trail`
- `ledger://agents/{id}/performance`
- `ledger://agents/{id}/sessions/{session_id}`
- `ledger://ledger/health`

## Streamlit playground dashboard

Launch the dashboard (presentation-only UI backed by real MCP and persisted state):

- `uv run streamlit run src/dashboard/streamlit_app.py`

Dashboard expectations:

- Requires `DATABASE_URL` to point to a writable PostgreSQL database.
- Workflow actions call `src/agents/runtime.py` and execute MCP-backed stages (no simulated outcomes).
- Read panels and event feed render persisted backend state.

## Expected concurrency-proof behavior

For [tests/test_concurrency.py](tests/test_concurrency.py), with real PostgreSQL:

- exactly one concurrent append succeeds
- exactly one concurrent append fails with `OptimisticConcurrencyError`
- final persisted stream state is deterministic:
  - event count: 2 (seed + winner)
  - final stream version: 2
  - stream positions: `[1, 2]`

## Repository layout

- `src/` core event store, domain aggregates, command handlers
- `tests/` unit, integration, and concurrency-proof tests
- `specs/` feature specs/plans/tasks and readiness evidence
- `DOMAIN_NOTES.md` implementation boundaries and deferred scope

## Operational readiness notes

- Use isolated/non-production databases for verification runs.
- Prefer repeatable `uv run ...` commands in local and CI workflows.
- Do not use fabricated outputs; readiness claims must map to real command results.

## Scope boundaries (interim)

Implemented now: EventStore core, minimum domain slice, readiness/concurrency proof artifacts,
compliance/audit write-side governance with replay + traceability tests, CQRS
projection read models with checkpointed daemon/rebuild behavior, load-time
upcasting compatibility, integrity chain verification, Gas Town recovery, MCP
tool/resource interface coverage with typed errors/lifecycle validation, and a
Streamlit playground dashboard for backend-backed demo/observability workflows,
plus LangGraph-backed agent orchestration with bounded LLM reasoning and safe
resume/reconciliation behavior.

Explicitly deferred: broader what-if/regulatory packaging work.
