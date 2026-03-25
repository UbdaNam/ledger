from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from src.dashboard.data_access import DashboardDataAccess
from src.models.events import BaseEvent, OptimisticConcurrencyError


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


class FakeProjectionDaemon:
    def __init__(self) -> None:
        self.calls = 0

    async def run_until_caught_up(self, *, max_iterations: int = 1000) -> int:
        self.calls += 1
        return 1


class FakeConcurrencyEventStore:
    def __init__(self) -> None:
        self._winner_chosen = False
        self._position = 1

    async def append(self, *, stream_id: str, events: list[BaseEvent], expected_version: int):
        if expected_version == 0:
            return [SimpleNamespace(stream_position=1, global_position=1)]

        if expected_version == 1:
            await asyncio.sleep(0)
            if not self._winner_chosen:
                self._winner_chosen = True
                self._position += 1
                return [SimpleNamespace(stream_position=2, global_position=self._position)]
            raise OptimisticConcurrencyError(stream_id, 1, 2)

        raise AssertionError("unexpected expected_version")


class FakeEventStore:
    def __init__(self, events: list[SimpleNamespace] | None = None) -> None:
        self._events = events or []

    async def load_all_raw(self, *, after_global_position: int, limit: int) -> list[SimpleNamespace]:
        return list(self._events)


class FakeResetEventStore(FakeEventStore):
    def __init__(self) -> None:
        super().__init__(events=[])
        self.executed_queries: list[str] = []

    async def execute(self, query: str, *args: object) -> str:
        self.executed_queries.append(query)
        return "TRUNCATE"


def test_sync_dashboard_adapter_uses_single_background_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    class LoopBoundEventStore:
        def __init__(self, dsn: str | None = None) -> None:
            self._dsn = dsn
            self._connect_loop = None

        async def connect(self) -> None:
            self._connect_loop = asyncio.get_running_loop()

        async def close(self) -> None:
            assert asyncio.get_running_loop() is self._connect_loop

        async def load_all_raw(self, *, after_global_position: int, limit: int) -> list[SimpleNamespace]:
            assert asyncio.get_running_loop() is self._connect_loop
            return []

    class LoopBoundMCP:
        def __init__(self, event_store: LoopBoundEventStore) -> None:
            self._event_store = event_store

    monkeypatch.setattr("src.dashboard.data_access.EventStore", LoopBoundEventStore)
    monkeypatch.setattr("src.dashboard.data_access.LedgerMCPServer", LoopBoundMCP)

    adapter = DashboardDataAccess(dsn="postgresql://example")
    try:
        result = adapter.load_event_feed(limit=10)
        assert result["ok"] is True
    finally:
        adapter.close()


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


@pytest.mark.asyncio
async def test_read_dashboard_views_syncs_projections_before_resource_reads() -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._mcp = FakeMCP([])
    adapter._event_store = FakeEventStore()
    adapter._projection_daemon = FakeProjectionDaemon()

    result = await adapter.read_dashboard_views_async(application_id="app-1", session_id="session-1")

    assert result["projection_sync_iterations"] == 1
    assert adapter._projection_daemon.calls == 1


@pytest.mark.asyncio
async def test_clear_demo_data_truncates_event_and_projection_tables() -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._mcp = FakeMCP([])
    adapter._event_store = FakeResetEventStore()
    adapter._projection_daemon = FakeProjectionDaemon()

    result = await adapter.clear_demo_data_async()

    assert result["ok"] is True
    assert adapter._event_store.executed_queries
    assert "TRUNCATE TABLE" in adapter._event_store.executed_queries[0]


@pytest.mark.asyncio
async def test_run_concurrency_probe_reports_one_winner_and_one_conflict() -> None:
    adapter = DashboardDataAccess.__new__(DashboardDataAccess)
    adapter._mcp = FakeMCP([])
    adapter._event_store = FakeConcurrencyEventStore()
    adapter._projection_daemon = FakeProjectionDaemon()

    result = await adapter.run_concurrency_probe_async()

    assert result["ok"] is True
    assert result["success_count"] == 1
    assert result["failure_count"] == 1
