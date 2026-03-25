from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import UUID, uuid4

import asyncpg

from src.models.events import (
    BaseEvent,
    DomainError,
    OptimisticConcurrencyError,
    StoredEvent,
    StreamMetadata,
    normalize_trace_metadata,
)
from src.upcasting.registry import UpcasterRegistry
from src.upcasting.upcasters import build_default_registry


@dataclass(frozen=True)
class StreamAppendRequest:
    stream_id: str
    events: list[BaseEvent]
    expected_version: int
    stream_metadata: dict[str, Any] | None = None


class EventStore:
    """PostgreSQL-backed append-only event store (Feature 1)."""

    def __init__(
        self,
        dsn: str | None = None,
        *,
        min_pool_size: int = 1,
        max_pool_size: int = 10,
        upcaster_registry: UpcasterRegistry | None = None,
        enable_upcasting: bool = True,
    ) -> None:
        self._dsn = dsn or os.getenv("DATABASE_URL")
        if not self._dsn:
            raise DomainError("DATABASE_URL is required")
        self._min_pool_size = min_pool_size
        self._max_pool_size = max_pool_size
        self._pool: asyncpg.Pool | None = None
        self._enable_upcasting = enable_upcasting
        self._upcaster_registry = upcaster_registry or (build_default_registry() if enable_upcasting else None)

    async def connect(self) -> None:
        if self._pool is None:
            self._pool = await asyncpg.create_pool(
                dsn=self._dsn,
                min_size=self._min_pool_size,
                max_size=self._max_pool_size,
            )

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    async def apply_schema(self, schema_path: str | Path = "src/schema.sql") -> None:
        conn = await self._acquire()
        try:
            sql = Path(schema_path).read_text(encoding="utf-8")
            await conn.execute(sql)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def append(
        self,
        stream_id: str,
        events: Iterable[BaseEvent],
        expected_version: int,
        stream_metadata: dict[str, Any] | None = None,
    ) -> list[StoredEvent]:
        buffered_events = list(events)
        result = await self.append_to_streams_atomic(
            [
                StreamAppendRequest(
                    stream_id=stream_id,
                    events=buffered_events,
                    expected_version=expected_version,
                    stream_metadata=stream_metadata,
                )
            ]
        )
        return result

    async def append_to_streams_atomic(self, requests: Iterable[StreamAppendRequest]) -> list[StoredEvent]:
        buffered_requests = list(requests)
        if not buffered_requests:
            raise DomainError("append_to_streams_atomic requires at least one request")

        normalized_requests: list[StreamAppendRequest] = []
        seen_stream_ids: set[str] = set()
        for request in buffered_requests:
            normalized_stream_id = request.stream_id.strip()
            if not normalized_stream_id:
                raise DomainError("stream_id must not be empty")
            if request.expected_version < 0:
                raise DomainError("expected_version must be >= 0")

            buffered_events = list(request.events)
            if not buffered_events:
                raise DomainError("append requires at least one event per stream")
            if normalized_stream_id in seen_stream_ids:
                raise DomainError(f"duplicate stream_id in atomic append request: {normalized_stream_id}")

            seen_stream_ids.add(normalized_stream_id)
            normalized_requests.append(
                StreamAppendRequest(
                    stream_id=normalized_stream_id,
                    events=buffered_events,
                    expected_version=request.expected_version,
                    stream_metadata=request.stream_metadata,
                )
            )

        conn = await self._acquire()
        try:
            async with conn.transaction():
                stream_ids_in_lock_order = sorted(request.stream_id for request in normalized_requests)
                for stream_id in stream_ids_in_lock_order:
                    await conn.execute(
                        """
                        INSERT INTO event_streams (stream_id)
                        VALUES ($1)
                        ON CONFLICT (stream_id) DO NOTHING
                        """,
                        stream_id,
                    )

                stream_rows = await conn.fetch(
                    """
                    SELECT stream_id, current_version, is_archived, metadata, created_at, updated_at, archived_at
                    FROM event_streams
                    WHERE stream_id = ANY($1::text[])
                    ORDER BY stream_id ASC
                    FOR UPDATE
                    """,
                    stream_ids_in_lock_order,
                )
                stream_row_map = {str(row["stream_id"]): row for row in stream_rows}

                for request in normalized_requests:
                    stream_row = stream_row_map.get(request.stream_id)
                    if stream_row is None:
                        raise DomainError(f"stream not found after initialization: {request.stream_id}")

                    actual_version = int(stream_row["current_version"])
                    if bool(stream_row["is_archived"]):
                        raise DomainError(f"stream '{request.stream_id}' is archived")
                    if request.expected_version != actual_version:
                        raise OptimisticConcurrencyError(request.stream_id, request.expected_version, actual_version)

                persisted_events: list[StoredEvent] = []
                operation_correlation_id = str(uuid4())
                operation_causation_id = str(uuid4())
                for request in normalized_requests:
                    stream_row = stream_row_map[request.stream_id]
                    actual_version = int(stream_row["current_version"])

                    for offset, event in enumerate(request.events, start=1):
                        event_id = uuid4()
                        stream_position = actual_version + offset
                        payload = _canonicalize_json(event.payload)
                        metadata = _canonicalize_json(
                            normalize_trace_metadata(
                                _canonicalize_json(event.metadata),
                                default_correlation_id=operation_correlation_id,
                                default_causation_id=operation_causation_id,
                            )
                        )

                        inserted = await conn.fetchrow(
                            """
                            INSERT INTO events (
                                event_id,
                                stream_id,
                                stream_position,
                                event_type,
                                event_version,
                                payload,
                                metadata
                            )
                            VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb)
                            RETURNING
                                event_id,
                                stream_id,
                                stream_position,
                                global_position,
                                event_type,
                                event_version,
                                payload,
                                metadata,
                                recorded_at
                            """,
                            event_id,
                            request.stream_id,
                            stream_position,
                            event.event_type,
                            event.event_version,
                            _to_canonical_json_text(payload),
                            _to_canonical_json_text(metadata),
                        )
                        if inserted is None:
                            raise DomainError("failed to insert event")

                        await conn.execute(
                            """
                            INSERT INTO outbox (
                                event_id,
                                stream_id,
                                global_position,
                                payload,
                                metadata
                            )
                            VALUES ($1, $2, $3, $4::jsonb, $5::jsonb)
                            """,
                            inserted["event_id"],
                            inserted["stream_id"],
                            inserted["global_position"],
                            _to_canonical_json_text(payload),
                            _to_canonical_json_text(metadata),
                        )

                        persisted_events.append(_to_stored_event(inserted))

                    next_version = actual_version + len(request.events)
                    merged_stream_metadata = _normalize_json_object(stream_row["metadata"])
                    if request.stream_metadata:
                        merged_stream_metadata.update(_canonicalize_json(request.stream_metadata))

                    await conn.execute(
                        """
                        UPDATE event_streams
                        SET current_version = $2,
                            metadata = $3::jsonb
                        WHERE stream_id = $1
                        """,
                        request.stream_id,
                        next_version,
                        _to_canonical_json_text(merged_stream_metadata),
                    )

                return persisted_events
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def load_stream(
        self,
        stream_id: str,
        from_position: int = 1,
        limit: int | None = None,
        *,
        apply_upcasting: bool = True,
    ) -> list[StoredEvent]:
        normalized_stream_id = stream_id.strip()
        if not normalized_stream_id:
            raise DomainError("stream_id must not be empty")
        if from_position < 1:
            raise DomainError("from_position must be >= 1")
        if limit is not None and limit <= 0:
            raise DomainError("limit must be > 0 when provided")

        conn = await self._acquire()
        try:
            if limit is None:
                rows = await conn.fetch(
                    """
                    SELECT
                        event_id,
                        stream_id,
                        stream_position,
                        global_position,
                        event_type,
                        event_version,
                        payload,
                        metadata,
                        recorded_at
                    FROM events
                    WHERE stream_id = $1 AND stream_position >= $2
                    ORDER BY stream_position ASC
                    """,
                    normalized_stream_id,
                    from_position,
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT
                        event_id,
                        stream_id,
                        stream_position,
                        global_position,
                        event_type,
                        event_version,
                        payload,
                        metadata,
                        recorded_at
                    FROM events
                    WHERE stream_id = $1 AND stream_position >= $2
                    ORDER BY stream_position ASC
                    LIMIT $3
                    """,
                    normalized_stream_id,
                    from_position,
                    limit,
                )
            stored_events = [_to_stored_event(row) for row in rows]
            return self._upcast_events_if_needed(stored_events, apply_upcasting=apply_upcasting)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def load_all(
        self,
        after_global_position: int = 0,
        limit: int = 1000,
        *,
        apply_upcasting: bool = True,
    ) -> list[StoredEvent]:
        if after_global_position < 0:
            raise DomainError("after_global_position must be >= 0")
        if limit <= 0:
            raise DomainError("limit must be > 0")

        conn = await self._acquire()
        try:
            rows = await conn.fetch(
                """
                SELECT
                    event_id,
                    stream_id,
                    stream_position,
                    global_position,
                    event_type,
                    event_version,
                    payload,
                    metadata,
                    recorded_at
                FROM events
                WHERE global_position > $1
                ORDER BY global_position ASC
                LIMIT $2
                """,
                after_global_position,
                limit,
            )
            stored_events = [_to_stored_event(row) for row in rows]
            return self._upcast_events_if_needed(stored_events, apply_upcasting=apply_upcasting)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def load_stream_raw(
        self,
        stream_id: str,
        from_position: int = 1,
        limit: int | None = None,
    ) -> list[StoredEvent]:
        return await self.load_stream(
            stream_id=stream_id,
            from_position=from_position,
            limit=limit,
            apply_upcasting=False,
        )

    async def load_all_raw(self, after_global_position: int = 0, limit: int = 1000) -> list[StoredEvent]:
        return await self.load_all(after_global_position=after_global_position, limit=limit, apply_upcasting=False)

    async def stream_version(self, stream_id: str) -> int:
        normalized_stream_id = stream_id.strip()
        if not normalized_stream_id:
            raise DomainError("stream_id must not be empty")

        conn = await self._acquire()
        try:
            version = await conn.fetchval(
                "SELECT current_version FROM event_streams WHERE stream_id = $1",
                normalized_stream_id,
            )
            return int(version) if version is not None else 0
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def archive_stream(
        self,
        stream_id: str,
        archived_by: str | None = None,
        reason: str | None = None,
    ) -> StreamMetadata:
        normalized_stream_id = stream_id.strip()
        if not normalized_stream_id:
            raise DomainError("stream_id must not be empty")

        conn = await self._acquire()
        try:
            async with conn.transaction():
                await conn.execute(
                    """
                    INSERT INTO event_streams (stream_id)
                    VALUES ($1)
                    ON CONFLICT (stream_id) DO NOTHING
                    """,
                    normalized_stream_id,
                )

                row = await conn.fetchrow(
                    """
                    SELECT stream_id, current_version, is_archived, metadata, created_at, updated_at, archived_at
                    FROM event_streams
                    WHERE stream_id = $1
                    FOR UPDATE
                    """,
                    normalized_stream_id,
                )
                if row is None:
                    raise DomainError(f"stream not found: {normalized_stream_id}")

                if bool(row["is_archived"]):
                    return _to_stream_metadata(row)

                merged_metadata = _normalize_json_object(row["metadata"])
                merged_metadata["archived"] = {
                    "at": datetime.now(timezone.utc).isoformat(),
                    "by": archived_by,
                    "reason": reason,
                }

                updated = await conn.fetchrow(
                    """
                    UPDATE event_streams
                    SET is_archived = TRUE,
                        archived_at = NOW(),
                        metadata = $2::jsonb
                    WHERE stream_id = $1
                    RETURNING stream_id, current_version, is_archived, metadata, created_at, updated_at, archived_at
                    """,
                    normalized_stream_id,
                    _to_canonical_json_text(_canonicalize_json(merged_metadata)),
                )
                if updated is None:
                    raise DomainError("failed to archive stream")
                return _to_stream_metadata(updated)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def get_stream_metadata(self, stream_id: str) -> StreamMetadata | None:
        normalized_stream_id = stream_id.strip()
        if not normalized_stream_id:
            raise DomainError("stream_id must not be empty")

        conn = await self._acquire()
        try:
            row = await conn.fetchrow(
                """
                SELECT stream_id, current_version, is_archived, metadata, created_at, updated_at, archived_at
                FROM event_streams
                WHERE stream_id = $1
                """,
                normalized_stream_id,
            )
            if row is None:
                return None
            return _to_stream_metadata(row)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def ensure_projection_checkpoint(self, projection_name: str) -> int:
        normalized_name = projection_name.strip()
        if not normalized_name:
            raise DomainError("projection_name must not be empty")

        conn = await self._acquire()
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO projection_checkpoints (projection_name, last_seen_global_position)
                VALUES ($1, 0)
                ON CONFLICT (projection_name)
                DO UPDATE SET projection_name = EXCLUDED.projection_name
                RETURNING last_seen_global_position
                """,
                normalized_name,
            )
            if row is None:
                raise DomainError("failed to ensure projection checkpoint")
            return int(row["last_seen_global_position"])
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def get_projection_checkpoint(self, projection_name: str) -> int:
        normalized_name = projection_name.strip()
        if not normalized_name:
            raise DomainError("projection_name must not be empty")

        conn = await self._acquire()
        try:
            value = await conn.fetchval(
                """
                SELECT last_seen_global_position
                FROM projection_checkpoints
                WHERE projection_name = $1
                """,
                normalized_name,
            )
            if value is None:
                return 0
            return int(value)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def advance_projection_checkpoint(self, projection_name: str, last_seen_global_position: int) -> int:
        normalized_name = projection_name.strip()
        if not normalized_name:
            raise DomainError("projection_name must not be empty")
        if last_seen_global_position < 0:
            raise DomainError("last_seen_global_position must be >= 0")

        conn = await self._acquire()
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO projection_checkpoints (projection_name, last_seen_global_position)
                VALUES ($1, $2)
                ON CONFLICT (projection_name)
                DO UPDATE SET last_seen_global_position = GREATEST(
                    projection_checkpoints.last_seen_global_position,
                    EXCLUDED.last_seen_global_position
                )
                RETURNING last_seen_global_position
                """,
                normalized_name,
                last_seen_global_position,
            )
            if row is None:
                raise DomainError("failed to advance projection checkpoint")
            return int(row["last_seen_global_position"])
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def reset_projection_checkpoint(self, projection_name: str) -> None:
        normalized_name = projection_name.strip()
        if not normalized_name:
            raise DomainError("projection_name must not be empty")

        conn = await self._acquire()
        try:
            await conn.execute(
                """
                INSERT INTO projection_checkpoints (projection_name, last_seen_global_position)
                VALUES ($1, 0)
                ON CONFLICT (projection_name)
                DO UPDATE SET last_seen_global_position = 0
                """,
                normalized_name,
            )
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def max_global_position(self) -> int:
        conn = await self._acquire()
        try:
            value = await conn.fetchval("SELECT COALESCE(MAX(global_position), 0) FROM events")
            return int(value or 0)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def execute(self, query: str, *args: Any) -> str:
        conn = await self._acquire()
        try:
            return await conn.execute(query, *args)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def fetchrow(self, query: str, *args: Any) -> asyncpg.Record | None:
        conn = await self._acquire()
        try:
            return await conn.fetchrow(query, *args)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def fetchval(self, query: str, *args: Any) -> Any:
        conn = await self._acquire()
        try:
            return await conn.fetchval(query, *args)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def fetch(self, query: str, *args: Any) -> list[asyncpg.Record]:
        conn = await self._acquire()
        try:
            rows = await conn.fetch(query, *args)
            return list(rows)
        finally:
            await self._pool.release(conn)  # type: ignore[union-attr]

    async def _acquire(self) -> Any:
        if self._pool is None:
            await self.connect()
        assert self._pool is not None
        return await self._pool.acquire()

    def _upcast_events_if_needed(self, events: list[StoredEvent], *, apply_upcasting: bool) -> list[StoredEvent]:
        if not apply_upcasting or not self._enable_upcasting or self._upcaster_registry is None:
            return events
        return [self._upcaster_registry.apply_to_current(event) for event in events]



def _to_stored_event(row: asyncpg.Record) -> StoredEvent:
    return StoredEvent(
        event_id=_to_uuid(row["event_id"]),
        stream_id=row["stream_id"],
        stream_position=int(row["stream_position"]),
        global_position=int(row["global_position"]),
        event_type=row["event_type"],
        event_version=int(row["event_version"]),
        payload=_normalize_json_object(row["payload"]),
        metadata=_normalize_json_object(row["metadata"]),
        recorded_at=row["recorded_at"],
    )



def _to_stream_metadata(row: asyncpg.Record) -> StreamMetadata:
    return StreamMetadata(
        stream_id=row["stream_id"],
        current_version=int(row["current_version"]),
        is_archived=bool(row["is_archived"]),
        metadata=_normalize_json_object(row["metadata"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        archived_at=row["archived_at"],
    )



def _to_uuid(value: UUID | str) -> UUID:
    if isinstance(value, UUID):
        return value
    return UUID(str(value))



def _canonicalize_json(value: Any) -> Any:
    """Return canonicalized JSON-compatible value with stable key ordering."""
    as_text = _to_canonical_json_text(value)
    return json.loads(as_text)



def _to_canonical_json_text(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _normalize_json_object(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        parsed = json.loads(value)
        if isinstance(parsed, dict):
            return parsed
        raise DomainError("JSON field must deserialize to an object")
    raise DomainError(f"Unsupported JSON field type: {type(value)!r}")
