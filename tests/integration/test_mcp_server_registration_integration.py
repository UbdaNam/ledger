from __future__ import annotations

import pytest

from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_server_lists_required_tools_and_resources() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store=event_store)

        tools = server.list_tools()
        resources = server.list_resources()

        tool_names = {tool.name for tool in tools}
        required_tools = {
            "submit_application",
            "record_credit_analysis",
            "record_fraud_screening",
            "record_compliance_check",
            "generate_decision",
            "record_human_review",
            "start_agent_session",
            "run_integrity_check",
        }
        assert required_tools.issubset(tool_names)

        resource_uris = {resource.uri_template for resource in resources}
        assert "ledger://ledger/health" in resource_uris

        summary = server.registration_summary()
        assert summary.tool_count >= len(required_tools)
        assert summary.resource_count >= 1
    finally:
        await event_store.close()
