from __future__ import annotations

from uuid import uuid4

import pytest

from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_projection_tables_accept_writes() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"
        view_id = f"app:{application_id}"

        await event_store.execute(
            """
            INSERT INTO application_summary_projection (
                application_id,
                submitted,
                credit_analysis_completed,
                last_event_global_position
            )
            VALUES ($1, TRUE, FALSE, 1)
            """,
            application_id,
        )
        await event_store.execute(
            """
            INSERT INTO agent_performance_projection (
                session_id,
                context_loaded,
                credit_analysis_completed,
                completion_count,
                last_event_global_position
            )
            VALUES ($1, TRUE, FALSE, 0, 1)
            """,
            session_id,
        )
        await event_store.execute(
            """
            INSERT INTO compliance_audit_projection (
                view_id,
                application_id,
                compliance_status,
                audit_entry_count,
                last_event_global_position
            )
            VALUES ($1, $2, 'initialized', 0, 1)
            """,
            view_id,
            application_id,
        )

        app_row = await event_store.fetchrow(
            "SELECT application_id, submitted FROM application_summary_projection WHERE application_id = $1",
            application_id,
        )
        agent_row = await event_store.fetchrow(
            "SELECT session_id, context_loaded FROM agent_performance_projection WHERE session_id = $1",
            session_id,
        )
        audit_row = await event_store.fetchrow(
            "SELECT view_id, compliance_status FROM compliance_audit_projection WHERE view_id = $1",
            view_id,
        )

        assert app_row is not None
        assert bool(app_row["submitted"]) is True
        assert agent_row is not None
        assert bool(agent_row["context_loaded"]) is True
        assert audit_row is not None
        assert str(audit_row["compliance_status"]) == "initialized"
    finally:
        await event_store.close()
