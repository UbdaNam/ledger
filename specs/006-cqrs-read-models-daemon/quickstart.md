# Quickstart — CQRS Read Models & Projection Daemon

## Purpose

Validate read-side projections and daemon behavior using real EventStore persistence.

## Prerequisites

- Python environment configured for repository
- PostgreSQL reachable via `DATABASE_URL`
- EventStore schema applied (`src/schema.sql`)

## 1) Run unit tests for projection logic

- execute projection applier unit tests
- verify event-to-row mapping and idempotent updates
- verify unknown event handling safety

Expected outcomes:

- deterministic projection row updates
- no crashes on unrelated event types

## 2) Run integration tests with real PostgreSQL

- persist write-side events through handlers/EventStore
- run projection daemon incrementally
- verify projection rows in all three projection tables

Expected outcomes:

- rows reflect persisted event history
- checkpoint rows progress correctly

## 3) Verify checkpoint restart behavior

- run daemon for initial batch
- stop/restart daemon
- run next batch from stored checkpoint

Expected outcomes:

- no skipped event ranges
- no duplicate outcomes from restart

## 4) Verify rebuild behavior

- clear projection tables/checkpoints
- replay full history via rebuild mode
- compare outputs to incremental run outputs

Expected outcomes:

- equivalent projection terminal state
- reproducibility from history confirmed

## 5) Verify lag handling assumptions

- create event backlog larger than one batch
- inspect lag before and after daemon passes

Expected outcomes:

- lag is measurable as pending global positions
- lag is treated as read-side concern only

## 6) Scope safety confirmation

Before completion, verify no deferred work was added:

- MCP resources/endpoints
- Streamlit/dashboard work
- LangGraph orchestration changes
- upcasting framework
- integrity subsystem
