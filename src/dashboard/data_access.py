from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


@dataclass(frozen=True)
class WorkflowStepResult:
    tool_name: str
    result: dict[str, Any]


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
        correlation_id = f"workflow-{uuid4()}"
        steps: list[tuple[str, dict[str, Any]]] = [
            (
                "start_agent_session",
                {
                    "session_id": session_id,
                    "context_source": "streamlit-control",
                    "model_version": "credit-v1",
                    "correlation_id": correlation_id,
                },
            ),
            (
                "submit_application",
                {
                    "application_id": application_id,
                    "applicant_id": "dashboard-applicant",
                    "requested_amount": 15000.0,
                    "correlation_id": correlation_id,
                },
            ),
            (
                "record_credit_analysis",
                {
                    "application_id": application_id,
                    "session_id": session_id,
                    "decision": "approved",
                    "score_band": "A",
                    "model_version": "credit-v1",
                    "correlation_id": correlation_id,
                },
            ),
            (
                "record_fraud_screening",
                {
                    "application_id": application_id,
                    "outcome": "pass",
                    "details": {"source": "dashboard"},
                    "correlation_id": correlation_id,
                },
            ),
            (
                "record_compliance_check",
                {
                    "application_id": application_id,
                    "check_name": "kyc",
                    "outcome": "pass",
                    "correlation_id": correlation_id,
                },
            ),
            (
                "generate_decision",
                {
                    "application_id": application_id,
                    "reason": "dashboard workflow path",
                    "correlation_id": correlation_id,
                },
            ),
            (
                "record_human_review",
                {
                    "application_id": application_id,
                    "reviewer_id": "dashboard-reviewer",
                    "review_outcome": "approved",
                    "notes": "Triggered from dashboard control panel",
                    "correlation_id": correlation_id,
                },
            ),
        ]

        step_results: list[WorkflowStepResult] = []
        for tool_name, arguments in steps:
            result = await self._mcp.call_tool(tool_name, arguments)
            step_results.append(WorkflowStepResult(tool_name=tool_name, result=result))
            if _is_hard_failure(result):
                break

        return {
            "ok": all(not _is_hard_failure(item.result) for item in step_results),
            "application_id": application_id,
            "session_id": session_id,
            "steps": [{"tool_name": item.tool_name, "result": item.result} for item in step_results],
        }

    def restart_or_resume(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        return _run(self.restart_or_resume_async(application_id=application_id, session_id=session_id))

    async def restart_or_resume_async(self, *, application_id: str, session_id: str) -> dict[str, Any]:
        session_resource = await self._mcp.read_resource(f"ledger://agents/{session_id}/sessions/{session_id}")
        data = session_resource.get("data", {})
        pending_items = list(data.get("pending_work_items", []))

        if not pending_items:
            return {
                "ok": True,
                "supported": False,
                "message": "No pending recovery work for this session.",
                "session": session_resource,
            }

        if "credit_analysis_completion" in pending_items:
            workflow_result = await self.run_workflow_async(application_id=application_id, session_id=session_id)
            return {
                "ok": workflow_result.get("ok", False),
                "supported": True,
                "message": "Resumed by executing remaining workflow path through MCP.",
                "resume_result": workflow_result,
                "session": session_resource,
            }

        return {
            "ok": False,
            "supported": False,
            "message": "Session has pending work not supported by dashboard resume path.",
            "pending_work_items": pending_items,
            "session": session_resource,
        }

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


def _is_hard_failure(result: dict[str, Any]) -> bool:
    if result.get("ok") is True:
        return False
    error_type = str(result.get("error_type", ""))
    if error_type in {"precondition_failed", "domain_rejection"}:
        return False
    return True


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
