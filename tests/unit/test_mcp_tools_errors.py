from __future__ import annotations

import pytest

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


@pytest.mark.asyncio
async def test_domain_failure_returns_typed_machine_reasonable_error_payload() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    result = await server.call_tool(
        "record_credit_analysis",
        {
            "application_id": "app-missing",
            "session_id": "session-missing",
            "decision": "approved",
            "score_band": "A",
        },
    )

    assert result["ok"] is False
    assert result["error_type"] in {"precondition_failed", "domain_rejection", "infrastructure_error"}
    assert isinstance(result.get("error_code"), str)
    assert isinstance(result.get("message"), str)
    assert isinstance(result.get("details"), dict)
    assert "retryable" in result
