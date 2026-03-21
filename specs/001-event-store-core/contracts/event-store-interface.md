# Contract: Event Store Core Interface

## Scope

Internal Python module contract for Feature 1. This is not a REST API.

## Module Surface

- `src/event_store.py`
- `src/models/events.py`

## Required Types (models)

### `BaseEvent`

- Represents input event before persistence.
- Required fields:
  - `event_type: str`
  - `event_version: int`
  - `payload: dict`
  - `metadata: dict | None`

### `StoredEvent`

- Represents persisted event from database.
- Required fields:
  - `event_id: UUID`
  - `stream_id: str`
  - `stream_position: int`
  - `global_position: int`
  - `event_type: str`
  - `event_version: int`
  - `payload: dict`
  - `metadata: dict`
  - `recorded_at: datetime`

### `StreamMetadata`

- Represents stream-level state and metadata.
- Required fields:
  - `stream_id: str`
  - `current_version: int`
  - `is_archived: bool`
  - `metadata: dict`
  - `created_at: datetime`
  - `updated_at: datetime`
  - `archived_at: datetime | None`

### Errors

- `DomainError`: base domain exception for expected operational failures.
- `OptimisticConcurrencyError(DomainError)`: raised when `expected_version` mismatches current stream version.

## Required Operations

### `append(stream_id, events, expected_version, stream_metadata=None) -> list[StoredEvent]`

- **Behavior**:
  - validates non-empty event list
  - checks stream archival state
  - validates `expected_version` against current stream version
  - assigns stream positions sequentially
  - writes event rows and outbox rows in the same transaction
  - updates/creates stream metadata row and version atomically
- **Failure contract**:
  - raises `OptimisticConcurrencyError` on stale expected version
  - raises `DomainError` on invalid input or archived stream append
  - guarantees no partial writes on failure

### `load_stream(stream_id, from_position=1, limit=None) -> list[StoredEvent]`

- Returns events ordered by `stream_position` ascending.
- Empty list for unknown stream.

### `load_all(after_global_position=0, limit=1000) -> list[StoredEvent]`

- Returns events ordered by `global_position` ascending.
- Supports deterministic pagination by last seen global position.

### `stream_version(stream_id) -> int`

- Returns current stream version (`0` for unknown stream).

### `archive_stream(stream_id, archived_by=None, reason=None) -> StreamMetadata`

- Marks stream archived (idempotent).
- Does not mutate historical events.

### `get_stream_metadata(stream_id) -> StreamMetadata | None`

- Returns stream metadata if stream exists, else `None`.

## Serialization Guidance

- Payload and metadata are serialized deterministically before persistence:
  - canonical JSON key ordering
  - UTF-8 encoding
  - stable representation for booleans/null/numbers
- Determinism is required for replay consistency and audit comparability.

## Transaction and Ordering Guarantees

- `append` is fully transactional.
- Stream ordering uses (`stream_id`, `stream_position`) uniqueness.
- Global ordering uses monotonic `global_position`.
- Outbox insert is atomic with event insert.
