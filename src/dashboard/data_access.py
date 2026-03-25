from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from src.agents.runtime import execute_agent_workflow, resume_agent_workflow
from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


class DashboardDataAccess:
    def __init__(self, dsn: str | None = None) -> None:
        self._event_store = EventStore(dsn=dsn)
        _run(self._event_store.connect())
        self._mcp = LedgerMCPServer(self._event_store)

    @classmethod
    async def create_async(cls, dsn: str | None = None) -> DashboardDataAccess:
        self = cls.__new__(cls)
        self._event_store = EventStore(dsn=dsn)
        await self._event_store.connect()
        self._mcp = LedgerMCPServer(self._event_store)
        return self

    @property
    def mcp(self) -> LedgerMCPServer:
        return self._mcp

    @property
    def event_store(self) -> EventStore:
        return self._event_store

    def close(self) -> None:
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
        return _run(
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

        ok = bool(start.get("ok") and submit.get("ok"))
        return {
            "ok": ok,
            "application_id": app_id,
            "session_id": sess_id,
            "sample_input_only": True,
            "results": {
                "start_agent_session": start,
                "submit_application": submit,
            },
        }

    def run_workflow(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return _run(self.run_workflow_async(application_id=application_id, session_id=session_id))

    async def run_workflow_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        result = await execute_agent_workflow(
            event_store=self._event_store,
            mcp_server=self._mcp,
            application_id=application_id,
            session_id=session_id,
            initiated_by="dashboard",
        )
        return result

    def restart_or_resume(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return _run(self.restart_or_resume_async(application_id=application_id, session_id=session_id))

    async def restart_or_resume_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return await resume_agent_workflow(
            event_store=self._event_store,
            mcp_server=self._mcp,
            application_id=application_id,
            session_id=session_id,
            initiated_by="dashboard",
        )

    def load_event_feed(
        self,
        *,
        after_global_position: int = 0,
        limit: int = 100,
        stream_filter: str | None = None,
        event_type_filter: str | None = None,
    ) -> dict[str, Any]:
        return _run(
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
        return _run(self.read_dashboard_views_async(application_id=application_id, session_id=session_id))

    async def read_dashboard_views_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        if not application_id.strip():
            raise ValueError("application_id must not be empty")
        if not session_id.strip():
            raise ValueError("session_id must not be empty")

        app = await self._mcp.read_resource(f"ledger://applications/{application_id}")
        compliance = await self._mcp.read_resource(f"ledger://applications/{application_id}/compliance")
        audit = await self._mcp.read_resource(f"ledger://applications/{application_id}/audit-trail")
        performance = await self._mcp.read_resource(f"ledger://agents/{session_id}/performance")
        session = await self._mcp.read_resource(f"ledger://agents/{session_id}/sessions/{session_id}")
        health = await self._mcp.read_resource("ledger://ledger/health")
        return {
            "application": app,
            "compliance": compliance,
            "audit": audit,
            "performance": performance,
            "session": session,
            "health": health,
        }

    def run_integrity_check(self) -> dict[str, Any]:
        return _run(self.run_integrity_check_async())

    async def run_integrity_check_async(self) -> dict[str, Any]:
        return await self._mcp.call_tool("run_integrity_check", {})

    def read_ledger_health(self) -> dict[str, Any]:
        return _run(self.read_ledger_health_async())

    async def read_ledger_health_async(self) -> dict[str, Any]:
        return await self._mcp.read_resource("ledger://ledger/health")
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
