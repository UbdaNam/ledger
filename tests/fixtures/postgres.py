from __future__ import annotations

import os
from pathlib import Path

from src.event_store import EventStore


def resolve_database_url() -> str:
    environment_database_url = os.getenv("DATABASE_URL")
    if environment_database_url:
        return environment_database_url

    env_file = Path(".env")
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "DATABASE_URL" and value.strip():
                return value.strip().strip('"').strip("'")

    raise RuntimeError("DATABASE_URL must be set for integration tests")


async def create_connected_event_store() -> EventStore:
    event_store = EventStore(dsn=resolve_database_url())
    await event_store.connect()
    await event_store.apply_schema("src/schema.sql")
    return event_store
