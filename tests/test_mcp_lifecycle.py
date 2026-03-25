from __future__ import annotations

from uuid import uuid4

import pytest

from src.mcp.server import LedgerMCPServer
from src.models.events import CAUSATION_ID_KEY, CORRELATION_ID_KEY
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.mcp_lifecycle import run_mcp_lifecycle
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_mcp_only_lifecycle_end_to_end_with_persistence_and_resources() -> None:
    event_store = await create_connected_event_store()
    try:
        server = LedgerMCPServer(event_store)
        application_id = f"mcp-lifecycle-{uuid4()}"
        session_id = f"mcp-lifecycle-session-{uuid4()}"
        correlation_id = f"corr-{uuid4()}"

        lifecycle_results = await run_mcp_lifecycle(
            server,
            application_id=application_id,
            session_id=session_id,
            correlation_id=correlation_id,
        )

        assert len(lifecycle_results) == 7
        assert all(result["ok"] is True for result in lifecycle_results)

        daemon = ProjectionDaemon(event_store)
        await daemon.run_until_caught_up()

        app_resource = await server.read_resource(f"ledger://applications/{application_id}")
        compliance_resource = await server.read_resource(f"ledger://applications/{application_id}/compliance")
        session_resource = await server.read_resource(
            f"ledger://agents/{session_id}/sessions/{session_id}"
        )

        assert app_resource["data"]["application_id"] == application_id
        assert compliance_resource["data"]["application_id"] == application_id
        assert session_resource["data"]["session_id"] == session_id

        loan_events = await event_store.load_stream(f"loan:{application_id}")
        compliance_events = await event_store.load_stream(f"compliance:{application_id}")
        audit_events = await event_store.load_stream(f"audit:{application_id}")

        assert len(loan_events) >= 2
        assert len(compliance_events) >= 3
        assert len(audit_events) >= 2

        all_events = [*loan_events, *compliance_events, *audit_events]
        all_positions = [event.global_position for event in all_events]
        assert len(all_positions) == len(set(all_positions))
        assert min(all_positions) > 0

        for event in all_events:
            assert event.metadata[CORRELATION_ID_KEY] == correlation_id
            assert isinstance(event.metadata[CAUSATION_ID_KEY], str)
            assert event.metadata[CAUSATION_ID_KEY].strip()

        integrity_result = await server.call_tool("run_integrity_check", {})
        assert integrity_result["ok"] is True
        assert integrity_result["is_valid"] is True
    finally:
        await event_store.close()
