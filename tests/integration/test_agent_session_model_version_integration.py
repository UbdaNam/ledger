from __future__ import annotations

from uuid import uuid4

import pytest

from src.commands.handlers import handle_credit_analysis_completed, handle_submit_application
from src.commands.models import CreditAnalysisCompletedCommand, SubmitApplicationCommand
from src.models.domain_event_types import AGENT_SESSION_CONTEXT_LOADED
from src.models.events import DomainError
from tests.fixtures.domain_events import build_base_event
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_credit_completion_rejects_mismatched_session_model_version() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="guard-user",
                requested_amount=10000.0,
            ),
            event_store,
        )

        session_stream_id = f"agent-session:{session_id}"
        await event_store.append(
            stream_id=session_stream_id,
            events=[
                build_base_event(
                    event_type=AGENT_SESSION_CONTEXT_LOADED,
                    payload={
                        "session_id": session_id,
                        "context_source": "integration",
                        "model_version": "credit-v2",
                    },
                )
            ],
            expected_version=0,
            stream_metadata={"session_id": session_id},
        )

        with pytest.raises(DomainError, match="model_version mismatch"):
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

        session_events = await event_store.load_stream(session_stream_id)
        assert all(event.event_type != "agent.credit_analysis_completed" for event in session_events)
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_credit_completion_accepts_matching_session_model_version() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="guard-user-2",
                requested_amount=11000.0,
            ),
            event_store,
        )

        session_stream_id = f"agent-session:{session_id}"
        await event_store.append(
            stream_id=session_stream_id,
            events=[
                build_base_event(
                    event_type=AGENT_SESSION_CONTEXT_LOADED,
                    payload={
                        "session_id": session_id,
                        "context_source": "integration",
                        "model_version": "credit-v3",
                    },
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
                model_version="credit-v3",
            ),
            event_store,
        )

        assert result.appended_event_count == 2
    finally:
        await event_store.close()
