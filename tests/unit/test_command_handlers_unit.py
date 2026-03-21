from __future__ import annotations

from uuid import uuid4

import pytest

from src.commands.handlers import handle_credit_analysis_completed, handle_submit_application
from src.commands.models import CreditAnalysisCompletedCommand, SubmitApplicationCommand
from src.models.events import DomainError
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_submit_handler_rejects_duplicate_submission_without_appending() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        stream_id = f"loan:{application_id}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="unit-applicant",
                requested_amount=10000.0,
            ),
            event_store,
        )
        version_before = await event_store.stream_version(stream_id)

        with pytest.raises(DomainError, match="already submitted"):
            await handle_submit_application(
                SubmitApplicationCommand(
                    application_id=application_id,
                    applicant_id="unit-applicant",
                    requested_amount=10000.0,
                ),
                event_store,
            )

        version_after = await event_store.stream_version(stream_id)
        assert version_before == 1
        assert version_after == version_before
    finally:
        await event_store.close()


@pytest.mark.asyncio
async def test_credit_analysis_handler_rejects_without_session_context_and_no_append() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"
        session_id = f"session-{uuid4()}"

        await handle_submit_application(
            SubmitApplicationCommand(
                application_id=application_id,
                applicant_id="unit-applicant",
                requested_amount=7000.0,
            ),
            event_store,
        )

        loan_stream_id = f"loan:{application_id}"
        session_stream_id = f"agent-session:{session_id}"
        loan_version_before = await event_store.stream_version(loan_stream_id)

        with pytest.raises(DomainError, match="context must be loaded"):
            await handle_credit_analysis_completed(
                CreditAnalysisCompletedCommand(
                    application_id=application_id,
                    session_id=session_id,
                    decision="approved",
                    score_band="A",
                ),
                event_store,
            )

        loan_version_after = await event_store.stream_version(loan_stream_id)
        session_version_after = await event_store.stream_version(session_stream_id)

        assert loan_version_before == 1
        assert loan_version_after == loan_version_before
        assert session_version_after == 0
    finally:
        await event_store.close()
