from __future__ import annotations

import pytest

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


def test_mcp_server_registers_required_tools_and_resources() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    tool_names = sorted(tool.name for tool in server.list_tools())
    resource_templates = sorted(resource.uri_template for resource in server.list_resources())

    assert tool_names == sorted(
        [
            "submit_application",
            "record_credit_analysis",
            "record_fraud_screening",
            "record_compliance_check",
            "generate_decision",
            "record_human_review",
            "start_agent_session",
            "run_integrity_check",
        ]
    )
    assert resource_templates == sorted(
        [
            "ledger://applications/{id}",
            "ledger://applications/{id}/compliance",
            "ledger://applications/{id}/audit-trail",
            "ledger://agents/{id}/performance",
            "ledger://agents/{id}/sessions/{session_id}",
            "ledger://ledger/health",
        ]
    )


@pytest.mark.asyncio
async def test_unknown_tool_returns_structured_error() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    result = await server.call_tool("unknown_tool", {})

    assert result["ok"] is False
    assert result["error_type"] == "not_found"
    assert result["error_code"] == "tool_not_found"
    assert result["suggested_action"] is not None
