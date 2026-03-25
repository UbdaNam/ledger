# Quickstart — Upcasting, Integrity & Gas Town Recovery

## Purpose

Validate schema-evolution compatibility, tamper-evident verification, and crash recovery from persisted history using real EventStore data.

## Prerequisites

- Python environment configured
- PostgreSQL reachable via `DATABASE_URL`
- schema applied from `src/schema.sql`

## 1) Run upcasting unit tests

- run `tests/test_upcasting.py`
- verify deterministic transformation behavior
- verify conservative `null` fallback when inference is not justified

Expected outcomes:

- transformed event views match current expected shape
- repeated runs produce identical outputs

## 2) Run upcasting immutability integration test

- persist legacy-version events
- load with upcasting enabled
- compare transformed view against raw persisted rows

Expected outcomes:

- transformed read shape is available
- raw payload and stored event_version remain unchanged in DB

## 3) Run integrity chain tests

- run unit and integration integrity tests
- verify pass on unmodified persisted history
- introduce controlled tamper mutation in test DB and re-run verify

Expected outcomes:

- baseline verification passes
- tampered verification fails and reports first failing position

## 4) Run Gas Town recovery tests

- run `tests/test_gas_town.py` and integration recovery test(s)
- seed complete and partial session histories
- reconstruct from event store only

Expected outcomes:

- complete history -> `READY_TO_CONTINUE`
- partial/incomplete history -> `NEEDS_RECONCILIATION`
- recent critical events preserved verbatim in reconstruction output

## 5) Scope and constitution confirmation

Before completion, verify:

- Event store remains source of truth
- No history rewrite is introduced
- No fake recovery/integrity/upcasting results are produced
- No MCP/Streamlit/LangGraph/bonus packaging work was added

## 6) Implementation evidence log (executed)

### Phase 2–4 (upcasting foundation + immutability)

- Command:
  - `uv run pytest tests/test_upcasting.py tests/integration/test_upcasting_integration.py -q`
- Result:
  - pass (unit + integration)
  - integration confirms load-time upcasting returns v2 shape while persisted DB row remains `event_version=1` and original payload

### Phase 5 (integrity chain)

- Command:
  - `uv run pytest tests/unit/test_integrity_chain.py tests/integration/test_integrity_chain_integration.py -q`
- Result:
  - pass (unit + integration)
  - baseline verification passes on unmodified rows
  - controlled tamper mutation fails verification with first failing global position surfaced

### Phase 6–7 (Gas Town recovery)

- Command:
  - `uv run pytest tests/test_gas_town.py tests/integration/test_gas_town_integration.py -q`
- Result:
  - pass (unit + integration)
  - complete histories classified `READY_TO_CONTINUE`
  - incomplete/partial histories classified `NEEDS_RECONCILIATION`
  - reconstruction uses persisted event store history only

### Consolidated feature command and result

- Command:
  - `uv run pytest tests/test_upcasting.py tests/test_gas_town.py tests/unit/test_integrity_chain.py tests/integration/test_upcasting_integration.py tests/integration/test_integrity_chain_integration.py tests/integration/test_gas_town_integration.py -q`
- Result:
  - `15 passed` (warning-only pytest cache path noise)

## 7) Deferred-scope confirmation

Explicitly not implemented in this feature:

- MCP interfaces/endpoints
- Streamlit/dashboard UI
- LangGraph UI orchestration wiring
- bonus what-if/regulatory packaging/export workflows

Implementation and tests were limited to:

- EventStore load-time upcasting
- persisted-history integrity verification
- persisted-history-only Gas Town recovery classification
