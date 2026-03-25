from __future__ import annotations

import pytest

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


@pytest.mark.asyncio
async def test_tool_request_validation_returns_typed_error() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    result = await server.call_tool(
        "submit_application",
        {
            "application_id": "app-1",
            "requested_amount": 10_000.0,
        },
    )

    assert result["ok"] is False
    assert result["error_type"] == "validation_error"
    assert result["error_code"] == "invalid_request"
    assert result["suggested_action"] is not None


@pytest.mark.asyncio
async def test_tool_rejects_unexpected_field_with_typed_error() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    result = await server.call_tool(
        "start_agent_session",
        {
            "session_id": "session-1",
            "context_source": "mcp",
            "unknown": True,
        },
    )

    assert result["ok"] is False
    assert result["error_type"] == "validation_error"
    assert result["error_code"] == "invalid_request"
