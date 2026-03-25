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
