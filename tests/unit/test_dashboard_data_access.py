from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from src.dashboard.data_access import DashboardDataAccess


class FakeMCP:
    def __init__(self, responses: list[dict[str, object]]) -> None:
        self._responses = responses
        self.calls: list[tuple[str, dict[str, object]]] = []

    async def call_tool(self, name: str, arguments: dict[str, object]) -> dict[str, object]:
        self.calls.append((name, arguments))
        if self._responses:
            return self._responses.pop(0)
        return {"ok": True, "tool_name": name}

    async def read_resource(self, uri: str) -> dict[str, object]:
        return {"ok": True, "uri": uri, "data": {}}


class FakeEventStore:
    def __init__(self, events: list[SimpleNamespace] | None = None) -> None:
        self._events = events or []

    async def load_all_raw(self, *, after_global_position: int, limit: int) -> list[SimpleNamespace]:
        return list(self._events)


@pytest.mark.asyncio
async def test_run_workflow_stops_on_infrastructure_failure() -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._mcp = FakeMCP(
        [
            {"ok": True},
            {"ok": True},
            {"ok": False, "error_type": "infrastructure_error", "message": "db unavailable"},
            {"ok": True},
        ]
    )
    adapter._event_store = FakeEventStore()

    result = await adapter.run_workflow_async(application_id="app-1", session_id="session-1")

    assert result["runtime_path"] == "agents.runtime"
    assert result["ok"] is False
    assert result["status"] in {"stopped", "reconciliation_required"}
    stage_results = result["execution"]["stage_results"]
    assert any(item.get("status") in {"failed", "stopped"} for item in stage_results)


@pytest.mark.asyncio
async def test_load_event_feed_applies_filters() -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._mcp = FakeMCP([])
    adapter._event_store = FakeEventStore(
        events=[
            SimpleNamespace(
                global_position=1,
                stream_id="loan:app-1",
                stream_position=1,
                event_type="application_submitted",
                recorded_at=datetime.now(timezone.utc),
            ),
            SimpleNamespace(
                global_position=2,
                stream_id="audit:app-1",
                stream_position=1,
                event_type="human_review_recorded",
                recorded_at=datetime.now(timezone.utc),
            ),
        ]
    )

    filtered = await adapter.load_event_feed_async(
        after_global_position=0,
        limit=100,
        stream_filter="audit",
        event_type_filter="human",
    )

    assert filtered["ok"] is True
    assert filtered["max_global_position_seen"] == 2
    assert len(filtered["events"]) == 1
    assert filtered["events"][0].stream_id == "audit:app-1"


@pytest.mark.asyncio
async def test_read_dashboard_views_rejects_empty_identifiers() -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._mcp = FakeMCP([])
    adapter._event_store = FakeEventStore()

    with pytest.raises(ValueError):
        await adapter.read_dashboard_views_async(application_id="", session_id="session-1")

    with pytest.raises(ValueError):
        await adapter.read_dashboard_views_async(application_id="app-1", session_id="")
