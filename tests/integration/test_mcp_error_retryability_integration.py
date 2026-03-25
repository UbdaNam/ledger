from __future__ import annotations

from uuid import uuid4

import pytest

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_domain_rejection_is_non_retryable() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-retry-domain-{uuid4()}"

        result = await server.call_tool(
            "generate_decision",
            {
                "application_id": application_id,
                "reason": "no-compliance-events-yet",
            },
        )

        assert result["ok"] is False
        assert result["retryable"] is False
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_infrastructure_error_is_retryable() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://127.0.0.1:1/ledger"))

    result = await server.call_tool(
        "submit_application",
        {
            "application_id": f"mcp-retry-infra-{uuid4()}",
            "applicant_id": "applicant-1",
            "requested_amount": 10000,
        },
    )

    assert result["ok"] is False
    assert result["error_type"] == "infrastructure_error"
    assert result["retryable"] is True
