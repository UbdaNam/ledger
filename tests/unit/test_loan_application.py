from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from src.aggregates.loan_application import (
    LOAN_APPLICATION_SUBMITTED,
    LOAN_CREDIT_ANALYSIS_COMPLETED,
    LoanApplication,
)
from src.models.events import DomainError, StoredEvent


def _stored_event(*, stream_id: str, stream_position: int, event_type: str, payload: dict) -> StoredEvent:
    return StoredEvent(
        event_id=uuid4(),
        stream_id=stream_id,
        stream_position=stream_position,
        global_position=stream_position,
        event_type=event_type,
        event_version=1,
        payload=payload,
        metadata={},
        recorded_at=datetime.now(timezone.utc),
    )


def test_replay_empty_stream_returns_initial_state() -> None:
    state = LoanApplication.replay("app-100", [])

    assert state.application_id == "app-100"
    assert state.submitted is False
    assert state.credit_analysis_completed is False
    assert state.last_credit_result is None


def test_replay_submission_and_completion_is_deterministic() -> None:
    stream_id = "loan:app-101"
    events = [
        _stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=LOAN_APPLICATION_SUBMITTED,
            payload={"application_id": "app-101", "applicant_id": "u-1", "requested_amount": 5000},
        ),
        _stored_event(
            stream_id=stream_id,
            stream_position=2,
            event_type=LOAN_CREDIT_ANALYSIS_COMPLETED,
            payload={"application_id": "app-101", "decision": "approved", "score_band": "A"},
        ),
    ]

    state_a = LoanApplication.replay("app-101", events)
    state_b = LoanApplication.replay("app-101", events)

    assert state_a == state_b
    assert state_a.submitted is True
    assert state_a.credit_analysis_completed is True
    assert state_a.last_credit_result == "approved"


def test_duplicate_submission_is_rejected() -> None:
    already_submitted = LoanApplication(
        application_id="app-102",
        submitted=True,
        credit_analysis_completed=False,
    )

    with pytest.raises(DomainError, match="already submitted"):
        already_submitted.decide_submit(applicant_id="u-1", requested_amount=1500)


def test_credit_completion_before_submission_is_rejected() -> None:
    initial = LoanApplication.initial("app-103")

    with pytest.raises(DomainError, match="requires prior submission"):
        initial.decide_credit_analysis_completed(decision="approved", score_band="A")
