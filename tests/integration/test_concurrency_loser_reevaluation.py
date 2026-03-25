from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest

from src.commands.handlers import handle_credit_analysis_completed, handle_submit_application
from src.commands.models import CreditAnalysisCompletedCommand, SubmitApplicationCommand
from src.models.domain_event_types import AGENT_SESSION_CONTEXT_LOADED
from src.models.events import DomainError
from tests.fixtures.domain_events import build_base_event
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_loser_path_reloads_replays_and_reevaluates_not_blind_retry() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="race-user",
                requested_amount=6800.0,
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
                        "context_source": "race-setup",
                        "model_version": "credit-v1",
                    },
                )
            ],
            expected_version=0,
            stream_metadata={"session_id": session_id},
        )

        first = CreditAnalysisCompletedCommand(
            application_id=application_id,
            session_id=session_id,
            decision="approved",
            score_band="A",
            model_version="credit-v1",
            correlation_id=f"corr-{uuid4()}",
            causation_id=f"cause-{uuid4()}",
        )
        second = CreditAnalysisCompletedCommand(
            application_id=application_id,
            session_id=session_id,
            decision="approved",
            score_band="A",
            model_version="credit-v1",
            correlation_id=f"corr-{uuid4()}",
            causation_id=f"cause-{uuid4()}",
        )

        results = await asyncio.gather(
            handle_credit_analysis_completed(first, event_store),
            handle_credit_analysis_completed(second, event_store),
            return_exceptions=True,
        )

        successes = [result for result in results if not isinstance(result, Exception)]
        failures = [result for result in results if isinstance(result, Exception)]

        assert len(successes) == 1
        assert len(failures) == 1
        assert isinstance(failures[0], DomainError)
        assert "re-evaluat" in str(failures[0])

        loan_events = await event_store.load_stream(f"loan:{application_id}")
        session_events = await event_store.load_stream(session_stream_id)

        assert len([e for e in loan_events if e.event_type == "loan.credit_analysis_completed"]) == 1
        assert len([e for e in session_events if e.event_type == "agent.credit_analysis_completed"]) == 1
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_loser_path_does_not_append_extra_events_after_re_evaluation() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="race-user-2",
                requested_amount=9200.0,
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
                        "context_source": "race-setup",
                        "model_version": "credit-v2",
                    },
                )
            ],
            expected_version=0,
            stream_metadata={"session_id": session_id},
        )

        first = CreditAnalysisCompletedCommand(
            application_id=application_id,
            session_id=session_id,
            decision="approved",
            score_band="A",
            model_version="credit-v2",
            correlation_id=f"corr-{uuid4()}",
            causation_id=f"cause-{uuid4()}",
        )
        second = CreditAnalysisCompletedCommand(
            application_id=application_id,
            session_id=session_id,
            decision="approved",
            score_band="A",
            model_version="credit-v2",
            correlation_id=f"corr-{uuid4()}",
            causation_id=f"cause-{uuid4()}",
        )

        results = await asyncio.gather(
            handle_credit_analysis_completed(first, event_store),
            handle_credit_analysis_completed(second, event_store),
            return_exceptions=True,
        )

        failures = [result for result in results if isinstance(result, Exception)]
        assert len(failures) == 1
        assert isinstance(failures[0], DomainError)
        assert "re-evaluat" in str(failures[0])

        loan_events = await event_store.load_stream(f"loan:{application_id}")
        session_events = await event_store.load_stream(session_stream_id)

        assert len([e for e in loan_events if e.event_type == "loan.credit_analysis_completed"]) == 1
        assert len([e for e in session_events if e.event_type == "agent.credit_analysis_completed"]) == 1
    finally:
        await event_store.close()
