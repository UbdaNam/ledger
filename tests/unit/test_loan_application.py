from __future__ import annotations

import pytest

from src.aggregates.loan_application import (
    LoanApplication,
)
from src.models.domain_event_types import (
    LOAN_APPLICATION_SUBMITTED,
    LOAN_CREDIT_ANALYSIS_COMPLETED,
)
from src.models.events import DomainError
from tests.fixtures.domain_events import build_stored_event


def test_replay_empty_stream_returns_initial_state() -> None:
    state = LoanApplication.replay("app-100", [])

    assert state.application_id == "app-100"
    assert state.submitted is False
    assert state.credit_analysis_completed is False
    assert state.last_credit_result is None
    assert state.lifecycle_phase == "initialized"


def test_replay_submission_and_completion_is_deterministic() -> None:
    stream_id = "loan:app-101"
    events = [
        build_stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=LOAN_APPLICATION_SUBMITTED,
            payload={"application_id": "app-101", "applicant_id": "u-1", "requested_amount": 5000},
        ),
        build_stored_event(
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
    assert state_a.lifecycle_phase == "credit_analysis_completed"


def test_lifecycle_phase_for_submitted_not_completed() -> None:
    submitted_only = LoanApplication(
        application_id="app-104",
        submitted=True,
        credit_analysis_completed=False,
        last_credit_result=None,
    )

    assert submitted_only.lifecycle_phase == "submitted"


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
