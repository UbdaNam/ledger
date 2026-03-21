from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest

from src.aggregates.agent_session import AgentSession
from src.aggregates.loan_application import LoanApplication
from src.commands.handlers import (
    AGENT_SESSION_CONTEXT_LOADED,
    CreditAnalysisCompletedCommand,
    SubmitApplicationCommand,
    handle_credit_analysis_completed,
    handle_submit_application,
)
from src.event_store import EventStore
from src.models.events import BaseEvent


def _resolve_database_url() -> str:
    environment_database_url = os.getenv("DATABASE_URL")
    if environment_database_url:
        return environment_database_url

    env_file = Path(".env")
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "DATABASE_URL" and value.strip():
                return value.strip().strip('"').strip("'")

    raise RuntimeError("DATABASE_URL must be set for integration tests")


@pytest.mark.asyncio
async def test_handle_submit_application_persists_and_replays_from_real_store() -> None:
    database_url = _resolve_database_url()

    event_store = EventStore(dsn=database_url)
    await event_store.connect()
    try:
        await event_store.apply_schema("src/schema.sql")

        application_id = f"app-{uuid4()}"
        command = SubmitApplicationCommand(
            application_id=application_id,
            applicant_id="applicant-1",
            requested_amount=25000.0,
        )

        result = await handle_submit_application(command, event_store)

        loan_stream_id = f"loan:{application_id}"
        persisted_events = await event_store.load_stream(loan_stream_id)
        replayed = LoanApplication.replay(application_id, persisted_events)

        assert result.command_name == "handle_submit_application"
        assert result.appended_event_count == 1
        assert persisted_events[-1].event_type == "loan.application_submitted"
        assert replayed.submitted is True
        assert replayed.credit_analysis_completed is False
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_handle_credit_analysis_completed_persists_dual_stream_events_and_replays() -> None:
    database_url = _resolve_database_url()

    event_store = EventStore(dsn=database_url)
    await event_store.connect()
    try:
        await event_store.apply_schema("src/schema.sql")

        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="applicant-2",
                requested_amount=5000.0,
            ),
            event_store,
        )

        session_stream_id = f"agent-session:{session_id}"
        await event_store.append(
            stream_id=session_stream_id,
            events=[
                BaseEvent(
                    event_type=AGENT_SESSION_CONTEXT_LOADED,
                    event_version=1,
                    payload={"session_id": session_id, "context_source": "test"},
                    metadata={},
                )
            ],
            expected_version=0,
            stream_metadata={"session_id": session_id},
        )

        result = await handle_credit_analysis_completed(
            CreditAnalysisCompletedCommand(
                application_id=application_id,
                session_id=session_id,
                decision="approved",
                score_band="A",
            ),
            event_store,
        )

        loan_stream_id = f"loan:{application_id}"
        loan_events = await event_store.load_stream(loan_stream_id)
        session_events = await event_store.load_stream(session_stream_id)

        replayed_loan = LoanApplication.replay(application_id, loan_events)
        replayed_session = AgentSession.replay(session_id, session_events)

        assert result.command_name == "handle_credit_analysis_completed"
        assert result.appended_event_count == 2
        assert loan_events[-1].event_type == "loan.credit_analysis_completed"
        assert session_events[-1].event_type == "agent.credit_analysis_completed"
        assert replayed_loan.credit_analysis_completed is True
        assert replayed_loan.last_credit_result == "approved"
        assert replayed_session.context_loaded is True
        assert replayed_session.credit_analysis_completed is True
    finally:
        await event_store.close()
