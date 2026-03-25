from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.mcp.resources import MCPResources


class _StubEventStore:
    async def fetchrow(self, query: str, *args):
        if "FROM application_summary_projection" in query:
            application_id = args[0]
            return {
                "application_id": application_id,
                "submitted": True,
                "credit_analysis_completed": True,
                "last_credit_decision": "approved",
                "compliance_status": "ready",
                "compliance_ready": True,
                "last_correlation_id": "corr",
                "last_causation_id": "cause",
                "last_event_global_position": 42,
                "updated_at": datetime.now(timezone.utc),
            }
        return None

    async def fetch(self, query: str, *args):
        return []

    async def load_stream_raw(self, stream_id: str):
        return []

    async def ensure_projection_checkpoint(self, projection_name: str):
        return 42

    async def max_global_position(self):
        return 42


@pytest.mark.asyncio
async def test_application_resource_schema_contains_required_envelope_fields() -> None:
    resources = MCPResources(_StubEventStore())

    result = await resources.read("ledger://applications/app-1")

    assert result["uri"] == "ledger://applications/app-1"
    assert result["resource_type"] == "application_summary"
    assert result["loaded_from"] == "projection"
    assert result["as_of_global_position"] == 42
    assert result["data"]["application_id"] == "app-1"


@pytest.mark.asyncio
async def test_ledger_health_resource_schema_contains_projection_lag_entries() -> None:
    resources = MCPResources(_StubEventStore())

    result = await resources.read("ledger://ledger/health")

    assert result["uri"] == "ledger://ledger/health"
    assert result["resource_type"] == "ledger_health"
    assert result["loaded_from"] == "projection"
    assert result["as_of_global_position"] == 42
    assert isinstance(result["data"]["projection_lags"], list)
    assert len(result["data"]["projection_lags"]) >= 1
