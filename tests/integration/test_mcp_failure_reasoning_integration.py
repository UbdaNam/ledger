from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_failure_payload_is_machine_reasonable_for_domain_rejection() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-failure-{uuid4()}"

        result = await server.call_tool(
            "generate_decision",
            {
                "application_id": application_id,
                "reason": "before-required-checks",
            },
        )

        assert result["ok"] is False
        assert result["error_type"] in {"precondition_failed", "domain_rejection"}
        assert result["error_code"] == "domain_rule_rejected"
        assert isinstance(result["details"], dict)
        assert isinstance(result["suggested_action"], str)
        assert result["retryable"] is False
    finally:
        await event_store.close()
