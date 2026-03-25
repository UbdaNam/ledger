# Implementation Plan: Streamlit Playground Dashboard

**Branch**: `009-streamlit-playground-dashboard` | **Date**: 2026-03-25 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/009-streamlit-playground-dashboard/spec.md`

## Summary

Build a demo-stable Streamlit dashboard as a strict presentation layer over the existing event-sourced backend.
The dashboard surfaces control actions, near-real-time event feed, aggregate/compliance/audit/session views,
and health/integrity/recovery state by invoking real backend paths (prefer MCP wrappers) and rendering persisted state.

## Technical Context

**Language/Version**: Python 3.12+  
**Primary Dependencies**: `streamlit`, existing `src/mcp/*`, `asyncpg`-backed `EventStore` and projections stack  
**Storage**: PostgreSQL event store + projection tables (existing schema)  
**Testing**: `pytest`, `pytest-asyncio`, focused backend-invocation verification + manual dashboard walkthrough validation  
**Target Platform**: Local dev and CI-ready Linux/Windows/macOS environments running Streamlit  
**Project Type**: Single backend project with presentation module (`src/dashboard`)  
**Performance Goals**: Near-real-time refresh loop (manual and timed refresh) with understandable recency indicators for demo usage  
**Constraints**: Presentation-only layer, no fake state, no domain-rule duplication, no bonus packaging scope  
**Scale/Scope**: Single-operator demo dashboard for enterprise walkthrough; focuses on observability + safe interaction with real backend

## Architecture and Design Decisions

### Dashboard architecture

- `src/dashboard/streamlit_app.py`: UI composition and panel orchestration only.
- `src/dashboard/data_access.py`: thin async/sync bridge to MCP server and EventStore-backed reads.
- `src/dashboard/components.py`: reusable rendering helpers (tables/status badges/errors/recency labels).
- `src/dashboard/state.py` (optional): minimal local presenter context (`selected_application_id`, `selected_session_id`, `last_refresh_at`) as non-authoritative UI state.

### Backend invocation strategy

- Preferred path: instantiate `LedgerMCPServer(EventStore(...))` and route actions through:
  - `call_tool(...)` for write and control operations
  - `read_resource(...)` for read panels
- Allow thin shared calls only where MCP does not expose needed behavior (e.g., safe list/lookup helpers), without embedding business logic.
- All writes and workflow actions must remain command-side backend execution; UI performs no rule evaluation.

### Panel structure

1. **Controls Panel**
   - initialize sample application
   - run MCP lifecycle path
   - restart/resume action (if supported by current persisted state)
   - explicit action result + error payload view
2. **Live Event Feed Panel**
   - latest events by `global_position` from persisted history
   - stream/event type filters and last-polled marker
3. **Application/Aggregate Status Panel**
   - application summary read view
   - key lifecycle and compliance readiness fields
4. **Compliance/Audit Panel**
   - compliance projection snapshot
   - audit trail stream-exception view
5. **Agent/Session Panel**
   - agent performance projection
   - session replay/recovery view (`ledger://agents/{id}/sessions/{session_id}`)
6. **Health/Integrity/Recovery Panel**
   - ledger health resource and projection lag
   - integrity check trigger/result (`run_integrity_check`)
   - recovery status details from session reconstruction output

### Refresh/update strategy

- Explicit refresh controls:
  - manual `Refresh now`
  - auto-refresh toggle with configurable interval (e.g., 2s, 5s, 10s)
- Every panel shows `as_of_global_position` or `last_refresh_at` indicator.
- Event feed uses incremental pull (`after_global_position`) where possible to reduce churn.
- Projection lag is displayed to explain potential divergence between write freshness and projection freshness.

### Sample-input strategy

- Control panel includes “Initialize sample application” action.
- Sample input fields are clearly labeled as demo seeding inputs only.
- Generated IDs are visibly marked (e.g., `demo-*`) and still persisted through real command paths.
- No simulated success path: results shown only after backend confirms action outcome.

### Future-proofing for presentation

- Keep panel layout composable and deterministic for live walkthrough sequence.
- Use stable naming and consistent status labeling for reviewer comprehension.
- Avoid coupling presentation components to specific workflow internals; rely on MCP contracts.

## Constitution Check

_GATE: Must pass before Phase 0 research. Re-check after Phase 1 design._

- [x] **Event-Sourced Truth First**: Dashboard renders event/projection state only from persisted backend outputs.
- [x] **No Fake Execution**: Actions invoke real backend calls; sample input is seed-only and not simulated output.
- [x] **Domain Logic Enforcement**: No business invariants implemented in Streamlit; handlers/aggregates remain authoritative.
- [x] **Structure & Submission Fidelity**: Scope limited to dashboard presentation and minimal support modules under `src/dashboard`.
- [x] **CQRS Discipline**: Commands via tools; reads via resources/projections with explicit stream exceptions.
- [x] **Real Testing**: Plan includes backend invocation verification and persisted-state panel verification, plus manual E2E demo path.
- [x] **Honest Presentation**: UI is non-authoritative and explicitly displays recency/lag markers.
- [x] **History-Preserving Evolution**: Feature consumes existing event history/versioning behavior without rewrite.
- [x] **Tradeoff Rule**: Chooses correctness and traceability over UI convenience shortcuts.

## Project Structure

### Documentation (this feature)

```text
specs/009-streamlit-playground-dashboard/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── dashboard-interface-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── dashboard/
│   ├── streamlit_app.py
│   ├── data_access.py
│   └── components.py
├── mcp/
│   ├── server.py
│   ├── tools.py
│   └── resources.py
├── projections/
│   ├── application_summary.py
│   ├── agent_performance.py
│   ├── compliance_audit.py
│   └── daemon.py
└── event_store.py

tests/
├── integration/
│   └── [dashboard-backend invocation verification tests]
└── unit/
    └── [dashboard data access/component tests]
```

**Structure Decision**: Single-project layout with a narrowly scoped `src/dashboard` presentation package that depends on existing MCP and backend modules.

## Verification Strategy

### Automated verification (minimal but real)

- Verify dashboard action adapters call MCP tools and return real envelopes.
- Verify read adapters call MCP resources and map persisted fields for panel rendering.
- Verify event feed fetch path returns persisted ordered events and respects incremental cursor behavior.
- Verify restart/resume action only appears/enables when supported by fetched backend state.

### Manual end-to-end demo validation

1. Launch dashboard and connect to real `DATABASE_URL`.
2. Initialize sample app from controls panel.
3. Run workflow path; confirm control responses show real tool output.
4. Observe event feed progression and `global_position` movement.
5. Validate application/compliance/audit/agent/session panels reflect same persisted context.
6. Trigger integrity check and inspect health/lag/recovery panel outputs.
7. Exercise restart/resume where state supports it and verify persisted updates.

Acceptance evidence is recorded in feature quickstart and tasks completion notes.

## Post-Design Constitution Re-check

- [x] Event store remains sole source of truth; dashboard state is non-authoritative.
- [x] No fake execution, fabricated progression, or synthetic read-model output is introduced.
- [x] Streamlit remains presentation-only; business rules stay in domain handlers/aggregates.
- [x] CQRS boundary preserved through MCP tool/resource separation.
- [x] Scope discipline maintained: no bonus what-if/regulatory packaging work.

## Complexity Tracking

No constitution violations requiring justification.
