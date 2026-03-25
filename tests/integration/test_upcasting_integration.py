from __future__ import annotations

import json
import pytest

from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.upcasting import clear_event_history, seed_legacy_agent_session


@pytest.mark.asyncio
async def test_upcasting_loads_new_shape_without_rewriting_raw_payload() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_event_history(event_store)
        session_id = "session-upcast-integration"
        await seed_legacy_agent_session(event_store, session_id=session_id, include_completion=False)

        upcasted = await event_store.load_stream(f"agent-session:{session_id}")
        raw = await event_store.load_stream_raw(f"agent-session:{session_id}")

        assert len(upcasted) == 1
        assert upcasted[0].event_version == 2
        assert "model_version" in upcasted[0].payload
        assert upcasted[0].payload["model_version"] is None

        assert len(raw) == 1
        assert raw[0].event_version == 1
        assert "model_version" not in raw[0].payload

        db_row = await event_store.fetchrow(
            """
            SELECT event_version, payload
            FROM events
            WHERE stream_id = $1 AND stream_position = 1
            """,
            f"agent-session:{session_id}",
        )
        assert db_row is not None
        assert int(db_row["event_version"]) == 1
        persisted_payload = db_row["payload"]
        if isinstance(persisted_payload, str):
            persisted_payload = json.loads(persisted_payload)
        assert isinstance(persisted_payload, dict)
        assert "model_version" not in persisted_payload
    finally:
        await event_store.close()
