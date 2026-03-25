from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from tests.fixtures.mcp_lifecycle import run_mcp_lifecycle
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_stream_exception_resources_read_audit_and_session_replay() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-stream-{uuid4()}"
        session_id = f"mcp-stream-session-{uuid4()}"

        results = await run_mcp_lifecycle(server, application_id=application_id, session_id=session_id)
        assert all(result["ok"] for result in results)

        audit_resource = await server.read_resource(f"ledger://applications/{application_id}/audit-trail")
        session_resource = await server.read_resource(
            f"ledger://agents/{session_id}/sessions/{session_id}"
        )

        assert audit_resource["loaded_from"] == "stream_exception"
        assert audit_resource["resource_type"] == "application_audit_trail"
        assert audit_resource["data"]["application_id"] == application_id
        assert len(audit_resource["data"]["events"]) >= 1

        assert session_resource["loaded_from"] == "stream_exception"
        assert session_resource["resource_type"] == "agent_session"
        assert session_resource["data"]["session_id"] == session_id
        assert session_resource["data"]["event_count"] >= 1
    finally:
        await event_store.close()
