from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_tools_execute_and_persist_real_events() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-app-{uuid4()}"
        session_id = f"mcp-session-{uuid4()}"

        start_result = await server.call_tool(
            "start_agent_session",
            {
                "session_id": session_id,
                "context_source": "integration-test",
                "model_version": "credit-v1",
            },
        )
        submit_result = await server.call_tool(
            "submit_application",
            {
                "application_id": application_id,
                "applicant_id": "applicant-1",
                "requested_amount": 20000,
            },
        )
        analysis_result = await server.call_tool(
            "record_credit_analysis",
            {
                "application_id": application_id,
                "session_id": session_id,
                "decision": "approved",
                "score_band": "A",
                "model_version": "credit-v1",
            },
        )
        integrity_result = await server.call_tool("run_integrity_check", {})

        assert start_result["ok"] is True
        assert submit_result["ok"] is True
        assert analysis_result["ok"] is True
        assert integrity_result["ok"] is True
        assert integrity_result["is_valid"] is True

        loan_events = await event_store.load_stream(f"loan:{application_id}")
        session_events = await event_store.load_stream(f"agent-session:{session_id}")

        assert len(loan_events) >= 2
        assert len(session_events) >= 2
    finally:
        await event_store.close()
