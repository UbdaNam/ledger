# Data Model: Event Store Core

## Overview

Feature 1 defines foundational event-store persistence entities for immutable history,
stream lifecycle metadata, global replay ordering, and durable outbox publication.

## Entities

### 1) Event (`events` table)

- **Purpose**: Immutable fact row for each persisted domain event.
- **Core fields**:
  - `event_id` (UUID, unique)
  - `stream_id` (text/UUID, indexed)
  - `stream_position` (bigint, sequential per stream)
  - `global_position` (bigint, unique monotonic ordering key)
  - `event_type` (text)
  - `event_version` (int)
  - `payload` (JSONB)
  - `metadata` (JSONB)
  - `recorded_at` (timestamptz)
- **Validation rules**:
  - `stream_position > 0`
  - uniqueness on (`stream_id`, `stream_position`)
  - event rows are append-only (no updates/deletes in application flow)
- **Relationships**:
  - many events belong to one stream (`event_streams.stream_id`)

### 2) Stream Metadata (`event_streams` table)

- **Purpose**: Fast stream version checks and lifecycle controls.
- **Core fields**:
  - `stream_id` (primary key)
  - `stream_type` (optional classification)
  - `current_version` (bigint)
  - `is_archived` (boolean)
  - `metadata` (JSONB)
  - `created_at` / `updated_at` / `archived_at` (timestamptz)
- **Validation rules**:
  - `current_version >= 0`
  - archived stream must not accept new appends
- **State transitions**:
  - `active -> archived` via `archive_stream`
  - no unarchive operation in Feature 1

### 3) Projection Checkpoint (`projection_checkpoints` table)

- **Purpose**: Foundation table for future projection workers to track progress.
- **Core fields**:
  - `projection_name` (primary key)
  - `last_seen_global_position` (bigint)
  - `updated_at` (timestamptz)
- **Validation rules**:
  - checkpoint position monotonically non-decreasing
- **Note**: Defined now for required schema completeness; operational use deferred.

### 4) Outbox Message (`outbox` table)

- **Purpose**: Durable integration/event dispatch records written atomically with events.
- **Core fields**:
  - `outbox_id` (bigserial or UUID primary key)
  - `event_id` (references persisted event identity)
  - `stream_id`
  - `global_position`
  - `payload` (JSONB)
  - `metadata` (JSONB)
  - `status` (pending/sent/failed, default pending)
  - `available_at` (timestamptz)
  - `created_at` / `processed_at` (timestamptz)
- **Validation rules**:
  - outbox row inserted in same transaction as corresponding event append
  - immutable linkage to source event (`event_id`, `global_position`)

## Logical Model Relationships

- One `event_streams` row to many `events` rows.
- One `events` row to one or many `outbox` rows (Feature 1 defaults to one-to-one unless batching is needed).
- `projection_checkpoints` references global ordering conceptually via `last_seen_global_position`.

## Operational Invariants

- Event history is immutable and append-only.
- Stream version increases exactly by number of appended events in successful transaction.
- Stream and global ordering remain deterministic for replay.
- Archival changes stream mutability, not historical event facts.
