from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_generate_decision_returns_typed_domain_error_when_preconditions_missing() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-precondition-{uuid4()}"

        result = await server.call_tool(
            "generate_decision",
            {
                "application_id": application_id,
                "reason": "attempt-before-checks",
            },
        )

        assert result["ok"] is False
        assert result["error_type"] in {"precondition_failed", "domain_rejection"}
        assert result["error_code"] == "domain_rule_rejected"
        assert isinstance(result.get("suggested_action"), str)
    finally:
        await event_store.close()
