# Research: Event Store Core

## Decision 1: Use `asyncpg` with Python 3.12 (managed by uv)

- **Decision**: Use `asyncpg` as the async PostgreSQL driver; run/install via uv.
- **Rationale**: High-performance async-native driver, explicit transaction control, simple dependency surface for Feature 1.
- **Alternatives considered**:
  - SQLAlchemy async engine: richer abstraction but unnecessary complexity for interim core.
  - psycopg3 async: viable, but `asyncpg` offers cleaner low-level transaction ergonomics for append flow.

## Decision 2: Immutable append-only `events` table with JSONB payload + metadata

- **Decision**: Persist each event as immutable row containing stream identity, stream position, global ordering key, event type/version, payload JSONB, metadata JSONB, and timestamps.
- **Rationale**: Preserves factual history and replay integrity while supporting metadata-rich auditing.
- **Alternatives considered**:
  - Split payload columns by event type: rigid and schema-heavy for evolving domain events.
  - Store all event data as opaque text blob: loses efficient metadata querying and validation.

## Decision 3: Ordering strategy = per-stream ordering + global ordering

- **Decision**: Maintain `stream_position` (strict per-stream sequence) and a globally monotonic event key (`global_position` via generated identity or monotonically increasing surrogate).
- **Rationale**: Supports deterministic `load_stream` replay and stable `load_all` sequencing.
- **Alternatives considered**:
  - Timestamp-only ordering: unsafe under clock skew and concurrent commits.
  - UUID-only ordering: not naturally sortable for deterministic global replay.

## Decision 4: Stream metadata in `event_streams`

- **Decision**: Keep one row per stream with current version, archival status, created/updated timestamps, and aggregate metadata fields.
- **Rationale**: Enables fast version checks and lifecycle operations without replacing event history.
- **Alternatives considered**:
  - Derive version purely from event count each append: expensive under write load.
  - Store metadata in external cache: violates source-of-truth discipline.

## Decision 5: Append transaction contract

- **Decision**: `append` performs expected-version validation, stream position assignment, event insertion, stream metadata update, outbox insertion, then commit in one DB transaction.
- **Rationale**: Guarantees optimistic concurrency correctness and outbox atomicity.
- **Alternatives considered**:
  - Two-phase event then outbox writes: risks divergence on partial failure.
  - Application-side locking only: race-prone under concurrent writers.

## Decision 6: Deterministic serialization guidance

- **Decision**: Serialize payload and metadata deterministically before persistence:
  - stable key ordering
  - UTF-8
  - canonical numeric/boolean/null JSON representation
  - avoid non-deterministic floating formatting where possible
- **Rationale**: Improves replay consistency, comparison, and audit reproducibility.
- **Alternatives considered**:
  - Best-effort default serializer: simpler but can produce non-deterministic representations.

## Decision 7: Required foundation tables retained in Feature 1

- **Decision**: Create `projection_checkpoints` and `outbox` now even if checkpoints are minimally used.
- **Rationale**: Required by acceptance scope and enables smooth future feature progression.
- **Alternatives considered**:
  - Delay table creation: fails interim deliverable requirements and increases migration risk.

## Decision 8: Keep implementation surface minimal and future-safe

- **Decision**: Deliver exactly required files plus minimal helper/test files only when necessary.
- **Rationale**: Meets submission-fidelity constraints and avoids premature architecture.
- **Alternatives considered**:
  - Introduce REST API or orchestration scaffolding now: out of scope and increases risk.

## Clarification Status

All technical context unknowns are resolved for this feature:

- Language/runtime: Python 3.12 + uv
- Storage: PostgreSQL
- Access style: async-friendly (`asyncpg`)
- Ordering semantics: stream + global deterministic ordering
- Serialization guidance: deterministic JSON conventions
