from __future__ import annotations

from uuid import uuid4

import pytest

from src.aggregates.agent_session import AgentSession
from src.aggregates.loan_application import LoanApplication
from src.commands.handlers import handle_credit_analysis_completed, handle_submit_application
from src.commands.models import CreditAnalysisCompletedCommand, SubmitApplicationCommand
from src.models.domain_event_types import AGENT_SESSION_CONTEXT_LOADED
from src.models.events import DomainError
from tests.fixtures.domain_events import build_base_event
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_handle_submit_application_persists_and_replays_from_real_store() -> None:
    event_store = await create_connected_event_store()
    try:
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
    event_store = await create_connected_event_store()
    try:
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
                build_base_event(
                    event_type=AGENT_SESSION_CONTEXT_LOADED,
                    payload={"session_id": session_id, "context_source": "test", "model_version": "credit-v1"},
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
                model_version="credit-v1",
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
        assert replayed_session.context_model_version == "credit-v1"
        assert loan_events[-1].metadata.get("correlation_id")
        assert loan_events[-1].metadata.get("causation_id")
        assert session_events[-1].metadata.get("correlation_id")
        assert session_events[-1].metadata.get("causation_id")
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_credit_analysis_completed_is_atomic_when_session_stream_is_archived() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="applicant-atomicity",
                requested_amount=9000.0,
            ),
            event_store,
        )

        session_stream_id = f"agent-session:{session_id}"
        await event_store.append(
            stream_id=session_stream_id,
            events=[
                build_base_event(
                    event_type=AGENT_SESSION_CONTEXT_LOADED,
                    payload={"session_id": session_id, "context_source": "test", "model_version": "credit-v1"},
                )
            ],
            expected_version=0,
            stream_metadata={"session_id": session_id},
        )
        await event_store.archive_stream(session_stream_id, archived_by="test", reason="atomicity-check")

        loan_stream_id = f"loan:{application_id}"
        version_before = await event_store.stream_version(loan_stream_id)

        with pytest.raises(DomainError, match="archived"):
            await handle_credit_analysis_completed(
                CreditAnalysisCompletedCommand(
                    application_id=application_id,
                    session_id=session_id,
                    decision="approved",
                    score_band="A",
                    model_version="credit-v1",
                ),
                event_store,
            )

        version_after = await event_store.stream_version(loan_stream_id)
        loan_events = await event_store.load_stream(loan_stream_id)

        assert version_before == 1
        assert version_after == 1
        assert all(event.event_type != "loan.credit_analysis_completed" for event in loan_events)
    finally:
        await event_store.close()
