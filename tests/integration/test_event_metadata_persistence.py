from __future__ import annotations

from uuid import uuid4

import pytest

from src.commands.handlers import handle_credit_analysis_completed, handle_submit_application
from src.commands.models import CreditAnalysisCompletedCommand, SubmitApplicationCommand
from src.models.domain_event_types import AGENT_SESSION_CONTEXT_LOADED
from tests.fixtures.domain_events import build_base_event
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_submit_command_persists_correlation_and_causation_metadata() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        correlation_id = f"corr-{uuid4()}"
        causation_id = f"cause-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="metadata-user",
                requested_amount=12000.0,
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )

        persisted = await event_store.load_stream(f"loan:{application_id}")
        assert persisted[-1].metadata["correlation_id"] == correlation_id
        assert persisted[-1].metadata["causation_id"] == causation_id
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_credit_completion_dual_stream_events_share_trace_metadata() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"
        correlation_id = f"corr-{uuid4()}"
        causation_id = f"cause-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="metadata-user-2",
                requested_amount=7500.0,
                correlation_id=correlation_id,
                causation_id=causation_id,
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
                        "context_source": "metadata-test",
                        "model_version": "credit-v1",
                    },
                )
            ],
            expected_version=0,
            stream_metadata={"session_id": session_id},
        )

        await handle_credit_analysis_completed(
            CreditAnalysisCompletedCommand(
                application_id=application_id,
                session_id=session_id,
                decision="approved",
                score_band="A",
                model_version="credit-v1",
                correlation_id=correlation_id,
                causation_id=causation_id,
            ),
            event_store,
        )

        loan_event = (await event_store.load_stream(f"loan:{application_id}"))[-1]
        session_event = (await event_store.load_stream(session_stream_id))[-1]

        assert loan_event.metadata["correlation_id"] == correlation_id
        assert session_event.metadata["correlation_id"] == correlation_id
        assert loan_event.metadata["causation_id"] == causation_id
        assert session_event.metadata["causation_id"] == causation_id
    finally:
        await event_store.close()
