from __future__ import annotations

import pytest

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


@pytest.mark.asyncio
async def test_validation_error_contract_contains_machine_reasonable_fields() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    result = await server.call_tool(
        "submit_application",
        {
            "application_id": "app-1",
            "requested_amount": 10000,
        },
    )

    assert result["ok"] is False
    assert result["error_type"] == "validation_error"
    assert isinstance(result["error_code"], str)
    assert isinstance(result["suggested_action"], str)
    assert result["retryable"] is False


@pytest.mark.asyncio
async def test_not_found_error_contract_contains_machine_reasonable_fields() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    result = await server.call_tool("does_not_exist", {})

    assert result["ok"] is False
    assert result["error_type"] == "not_found"
    assert isinstance(result["error_code"], str)
    assert isinstance(result["suggested_action"], str)
    assert result["retryable"] is False
