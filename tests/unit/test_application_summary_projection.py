from __future__ import annotations

from src.models.domain_event_types import (
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_READINESS_MARKED,
    COMPLIANCE_RECORD_INITIALIZED,
    LOAN_APPLICATION_SUBMITTED,
    LOAN_CREDIT_ANALYSIS_COMPLETED,
)
from src.projections.application_summary import ApplicationSummaryProjection
from tests.fixtures.domain_events import build_stored_event


def test_application_summary_maps_loan_and_compliance_events() -> None:
    projection = ApplicationSummaryProjection()

    submitted_patch = projection.map_event(
        build_stored_event(
            stream_id="loan:app-001",
            stream_position=1,
            event_type=LOAN_APPLICATION_SUBMITTED,
            payload={"application_id": "app-001", "applicant_id": "u-1", "requested_amount": 10.0},
        )
    )
    assert submitted_patch is not None
    assert submitted_patch.application_id == "app-001"
    assert submitted_patch.submitted is True

    credit_patch = projection.map_event(
        build_stored_event(
            stream_id="loan:app-001",
            stream_position=2,
            event_type=LOAN_CREDIT_ANALYSIS_COMPLETED,
            payload={"application_id": "app-001", "decision": "approved", "score_band": "A"},
        )
    )
    assert credit_patch is not None
    assert credit_patch.credit_analysis_completed is True
    assert credit_patch.last_credit_decision == "approved"

    check_patch = projection.map_event(
        build_stored_event(
            stream_id="compliance:app-001",
            stream_position=2,
            event_type=COMPLIANCE_CHECK_RECORDED,
            payload={
                "application_id": "app-001",
                "check_name": "kyc",
                "outcome": "fail",
                "details": {},
            },
        )
    )
    assert check_patch is not None
    assert check_patch.compliance_status == "blocked"

    readiness_patch = projection.map_event(
        build_stored_event(
            stream_id="compliance:app-001",
            stream_position=3,
            event_type=COMPLIANCE_READINESS_MARKED,
            payload={"application_id": "app-001", "reason": "all good"},
        )
    )
    assert readiness_patch is not None
    assert readiness_patch.compliance_status == "ready"
    assert readiness_patch.compliance_ready is True


def test_application_summary_ignores_unknown_event() -> None:
    projection = ApplicationSummaryProjection()

    patch = projection.map_event(
        build_stored_event(
            stream_id="loan:app-002",
            stream_position=1,
            event_type="unknown.event",
            payload={"application_id": "app-002"},
        )
    )

    assert patch is None


def test_application_summary_initialized_payload_maps() -> None:
    projection = ApplicationSummaryProjection()

    patch = projection.map_event(
        build_stored_event(
            stream_id="compliance:app-003",
            stream_position=1,
            event_type=COMPLIANCE_RECORD_INITIALIZED,
            payload={"application_id": "app-003"},
        )
    )

    assert patch is not None
    assert patch.compliance_status == "initialized"
    assert patch.compliance_ready is False
