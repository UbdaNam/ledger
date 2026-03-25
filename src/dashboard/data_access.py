from __future__ import annotations

import asyncio
import threading
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from src.agents.runtime import execute_agent_workflow, resume_agent_workflow
from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer
from src.models.events import BaseEvent, DomainError, OptimisticConcurrencyError
from src.projections.daemon import ProjectionDaemon


class DashboardDataAccess:
    def __init__(self, dsn: str | None = None) -> None:
        self._sync_runner = _BackgroundLoopRunner()
        self._event_store = EventStore(dsn=dsn)
        self._sync_runner.run(self._event_store.connect())
        self._mcp = LedgerMCPServer(self._event_store)
        self._projection_daemon = ProjectionDaemon(self._event_store)

    @classmethod
    async def create_async(cls, dsn: str | None = None) -> DashboardDataAccess:
        self = cls.__new__(cls)
        self._event_store = EventStore(dsn=dsn)
        await self._event_store.connect()
        self._mcp = LedgerMCPServer(self._event_store)
        self._projection_daemon = ProjectionDaemon(self._event_store)
        return self

    @property
    def mcp(self) -> LedgerMCPServer:
        return self._mcp

    @property
    def event_store(self) -> EventStore:
        return self._event_store

    def close(self) -> None:
        if hasattr(self, "_sync_runner"):
            try:
                self._sync_runner.run(self._event_store.close())
            finally:
                self._sync_runner.close()
            return
        _run(self._event_store.close())

    async def close_async(self) -> None:
        await self._event_store.close()

    def initialize_sample_application(
        self,
        *,
        application_id: str | None = None,
        session_id: str | None = None,
        requested_amount: float = 15000.0,
    ) -> dict[str, Any]:
        return self._run_sync(
            self.initialize_sample_application_async(
                application_id=application_id,
                session_id=session_id,
                requested_amount=requested_amount,
            )
        )

    async def initialize_sample_application_async(
        self,
        *,
        application_id: str | None = None,
        session_id: str | None = None,
        requested_amount: float = 15000.0,
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        app_id = application_id or f"demo-app-{uuid4()}"
        sess_id = session_id or f"demo-session-{uuid4()}"
        correlation_id = f"demo-seed-{now.strftime('%Y%m%d%H%M%S')}-{uuid4()}"

        start = await self._mcp.call_tool(
            "start_agent_session",
            {
                "session_id": sess_id,
                "context_source": "streamlit-sample-input",
                "model_version": "credit-v1",
                "correlation_id": correlation_id,
            },
        )
        submit = await self._mcp.call_tool(
            "submit_application",
            {
                "application_id": app_id,
                "applicant_id": "sample-input-applicant",
                "requested_amount": float(requested_amount),
                "correlation_id": correlation_id,
            },
        )

        projection_iterations = await self._sync_projections()

        ok = bool(start.get("ok") and submit.get("ok"))
        return {
            "ok": ok,
            "application_id": app_id,
            "session_id": sess_id,
            "sample_input_only": True,
            "projection_sync_iterations": projection_iterations,
            "results": {
                "start_agent_session": start,
                "submit_application": submit,
            },
        }

    def run_workflow(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return self._run_sync(self.run_workflow_async(application_id=application_id, session_id=session_id))

    async def run_workflow_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        result = await execute_agent_workflow(
            event_store=self._event_store,
            mcp_server=self._mcp,
            application_id=application_id,
            session_id=session_id,
            initiated_by="dashboard",
        )
        result["projection_sync_iterations"] = await self._sync_projections()
        return result

    def restart_or_resume(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return self._run_sync(self.restart_or_resume_async(application_id=application_id, session_id=session_id))

    async def restart_or_resume_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        result = await resume_agent_workflow(
            event_store=self._event_store,
            mcp_server=self._mcp,
            application_id=application_id,
            session_id=session_id,
            initiated_by="dashboard",
        )
        result["projection_sync_iterations"] = await self._sync_projections()
        return result

    def load_event_feed(
        self,
        *,
        after_global_position: int = 0,
        limit: int = 100,
        stream_filter: str | None = None,
        event_type_filter: str | None = None,
    ) -> dict[str, Any]:
        return self._run_sync(
            self.load_event_feed_async(
                after_global_position=after_global_position,
                limit=limit,
                stream_filter=stream_filter,
                event_type_filter=event_type_filter,
            )
        )

    async def load_event_feed_async(
        self,
        *,
        after_global_position: int = 0,
        limit: int = 100,
        stream_filter: str | None = None,
        event_type_filter: str | None = None,
    ) -> dict[str, Any]:
        events = await self._event_store.load_all_raw(after_global_position=after_global_position, limit=limit)
        normalized_stream_filter = (stream_filter or "").strip().lower()
        normalized_event_type_filter = (event_type_filter or "").strip().lower()
        if normalized_stream_filter:
            events = [event for event in events if normalized_stream_filter in event.stream_id.lower()]
        if normalized_event_type_filter:
            events = [event for event in events if normalized_event_type_filter in event.event_type.lower()]
        max_position = max((event.global_position for event in events), default=after_global_position)
        return {
            "ok": True,
            "after_global_position": after_global_position,
            "max_global_position_seen": max_position,
            "events": events,
        }

    def read_dashboard_views(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return self._run_sync(self.read_dashboard_views_async(application_id=application_id, session_id=session_id))

    async def read_dashboard_views_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        if not application_id.strip():
            raise ValueError("application_id must not be empty")
        if not session_id.strip():
            raise ValueError("session_id must not be empty")

        projection_iterations = await self._sync_projections()

        app = await self._read_resource_with_projection_fallback(
            f"ledger://applications/{application_id}",
            fallback={
                "uri": f"ledger://applications/{application_id}",
                "resource_type": "application_summary",
                "loaded_from": "projection_fallback",
                "as_of_global_position": None,
                "data": {
                    "application_id": application_id,
                    "submitted": False,
                    "credit_analysis_completed": False,
                    "last_credit_decision": None,
                    "compliance_status": "pending_projection",
                    "compliance_ready": False,
                    "last_event_global_position": None,
                },
                "warning": {
                    "code": "application_projection_pending",
                    "message": "Application projection is not materialized yet.",
                },
            },
        )
        compliance = await self._read_resource_with_projection_fallback(
            f"ledger://applications/{application_id}/compliance",
            fallback={
                "uri": f"ledger://applications/{application_id}/compliance",
                "resource_type": "application_compliance",
                "loaded_from": "projection_fallback",
                "as_of_global_position": None,
                "data": {
                    "application_id": application_id,
                    "compliance_status": "pending_projection",
                    "readiness_reason": "compliance projection not materialized yet",
                    "audit_entry_count": 0,
                    "last_event_global_position": None,
                },
                "warning": {
                    "code": "compliance_projection_pending",
                    "message": "Compliance projection is not materialized yet.",
                },
            },
        )
        audit = await self._mcp.read_resource(f"ledger://applications/{application_id}/audit-trail")
        performance = await self._read_resource_with_projection_fallback(
            f"ledger://agents/{session_id}/performance",
            fallback={
                "uri": f"ledger://agents/{session_id}/performance",
                "resource_type": "agent_performance",
                "loaded_from": "projection_fallback",
                "as_of_global_position": None,
                "data": {
                    "agent_id": session_id,
                    "rows": [],
                },
                "warning": {
                    "code": "agent_performance_projection_pending",
                    "message": "Agent performance projection is not materialized yet.",
                },
            },
        )
        session = await self._mcp.read_resource(f"ledger://agents/{session_id}/sessions/{session_id}")
        health = await self._mcp.read_resource("ledger://ledger/health")
        return {
            "application": app,
            "compliance": compliance,
            "audit": audit,
            "performance": performance,
            "session": session,
            "health": health,
            "projection_sync_iterations": projection_iterations,
        }

    def run_integrity_check(self) -> dict[str, Any]:
        return self._run_sync(self.run_integrity_check_async())

    async def run_integrity_check_async(self) -> dict[str, Any]:
        return await self._mcp.call_tool("run_integrity_check", {})

    def read_ledger_health(self) -> dict[str, Any]:
        return self._run_sync(self.read_ledger_health_async())

    async def read_ledger_health_async(self) -> dict[str, Any]:
        return await self._mcp.read_resource("ledger://ledger/health")

    def clear_demo_data(self) -> dict[str, Any]:
        return self._run_sync(self.clear_demo_data_async())

    async def clear_demo_data_async(self) -> dict[str, Any]:
        await self._event_store.execute(
            """
            TRUNCATE TABLE
                application_summary_projection,
                agent_performance_projection,
                compliance_audit_projection,
                projection_checkpoints,
                outbox,
                events,
                event_streams
            RESTART IDENTITY
            """
        )
        return {
            "ok": True,
            "action": "clear_demo_data",
            "message": "All event-store and projection tables were cleared for a fresh run.",
        }

    def run_concurrency_probe(self) -> dict[str, Any]:
        return self._run_sync(self.run_concurrency_probe_async())

    async def run_concurrency_probe_async(self) -> dict[str, Any]:
        stream_id = f"concurrency-probe:{uuid4()}"
        seed_event = BaseEvent(event_type="concurrency_probe_seeded", event_version=1, payload={"stream_id": stream_id})
        await self._event_store.append(stream_id=stream_id, events=[seed_event], expected_version=0)

        async def _attempt(tag: str) -> dict[str, Any]:
            candidate = BaseEvent(
                event_type="concurrency_probe_competing_append",
                event_version=1,
                payload={"stream_id": stream_id, "attempt": tag},
            )
            try:
                stored = await self._event_store.append(stream_id=stream_id, events=[candidate], expected_version=1)
                return {
                    "attempt": tag,
                    "ok": True,
                    "stream_position": int(stored[0].stream_position),
                    "global_position": int(stored[0].global_position),
                }
            except OptimisticConcurrencyError as exc:
                return {
                    "attempt": tag,
                    "ok": False,
                    "error_type": "optimistic_concurrency_error",
                    "message": str(exc),
                }

        left, right = await asyncio.gather(_attempt("left"), _attempt("right"))
        outcomes = [left, right]
        successes = [item for item in outcomes if item.get("ok")]
        failures = [item for item in outcomes if not item.get("ok")]

        invariant_holds = len(successes) == 1 and len(failures) == 1
        return {
            "ok": invariant_holds,
            "action": "run_concurrency_probe",
            "stream_id": stream_id,
            "invariant": "exactly_one_success_and_one_optimistic_concurrency_failure",
            "success_count": len(successes),
            "failure_count": len(failures),
            "outcomes": outcomes,
        }

    async def _sync_projections(self) -> int:
        if not hasattr(self, "_projection_daemon"):
            return 0
        return int(await self._projection_daemon.run_until_caught_up(max_iterations=20))

    async def _read_resource_with_projection_fallback(self, uri: str, *, fallback: dict[str, Any]) -> dict[str, Any]:
        try:
            return await self._mcp.read_resource(uri)
        except DomainError as exc:
            if "projection not found" in str(exc).lower():
                return fallback
            raise

    def _run_sync(self, coro: Any) -> Any:
        if hasattr(self, "_sync_runner"):
            return self._sync_runner.run(coro)
        return _run(coro)


class _BackgroundLoopRunner:
    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._closed = False
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run_loop, name="dashboard-data-access-loop", daemon=True)
        self._thread.start()
        self._ready.wait()

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._ready.set()
        self._loop.run_forever()

    def run(self, coro: Any) -> Any:
        if self._closed:
            raise RuntimeError("DashboardDataAccess loop runner is already closed")
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=2)
        self._loop.close()


def _run(coro: Any) -> Any:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    if loop.is_running():
        raise RuntimeError(
            "Synchronous dashboard adapter methods cannot run inside an active event loop. "
            "Use the corresponding *_async method in async contexts."
        )
    return loop.run_until_complete(coro)
