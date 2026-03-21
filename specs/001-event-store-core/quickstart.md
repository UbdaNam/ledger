# Quickstart: Event Store Core (Feature 1)

## Prerequisites

- Python 3.12
- uv installed
- PostgreSQL 16 running and reachable

## 1) Create environment and install dependencies

- Initialize project with uv.
- Add dependencies: `asyncpg`, `pydantic`.
- Add test dependencies: `pytest`, `pytest-asyncio`.

## 2) Prepare PostgreSQL database

- Create a local database (example: `ledger_dev`).
- Configure connection string via environment variable, e.g. `DATABASE_URL`.

## 3) Apply schema

- Execute `src/schema.sql` against PostgreSQL.
- Verify required tables exist:
  - `events`
  - `event_streams`
  - `projection_checkpoints`
  - `outbox`

## 4) Implement required files

- `src/models/events.py`
  - `BaseEvent`
  - `StoredEvent`
  - `StreamMetadata`
  - `DomainError`
  - `OptimisticConcurrencyError`
- `src/event_store.py`
  - `append`
  - `load_stream`
  - `load_all`
  - `stream_version`
  - `archive_stream`
  - `get_stream_metadata`

## 5) Verify append transaction flow

Use sample test inputs only.

- Start with a new stream (`expected_version=0`).
- Append one or more events.
- Confirm:
  - event rows inserted
  - stream version incremented
  - outbox rows inserted
  - all changes committed together

## 6) Verify concurrency and replay

- Attempt stale `expected_version` append and confirm `OptimisticConcurrencyError`.
- Validate `load_stream` returns stream-ordered events.
- Validate `load_all` returns globally ordered events.

## 7) Verify metadata and archival

- Read metadata via `get_stream_metadata`.
- Archive stream via `archive_stream`.
- Confirm subsequent append is rejected and historical rows remain unchanged.

## Acceptance Checklist

- Schema applies cleanly on real PostgreSQL.
- Append/load operations function against the database.
- Metadata and archival behavior are correct.
- Scope remains event-store core only (no aggregates/handlers/API/MCP/UI/orchestration).
