from __future__ import annotations

from src.aggregates.compliance_record import ComplianceRecord
from src.models.domain_event_types import (
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_READINESS_MARKED,
    COMPLIANCE_RECORD_INITIALIZED,
)
from src.models.events import DomainError
from tests.fixtures.domain_events import build_stored_event


def test_compliance_replay_empty_stream_returns_initial_state() -> None:
    state = ComplianceRecord.replay("app-c-001", [])

    assert state.application_id == "app-c-001"
    assert state.initialized is False
    assert state.status == "uninitialized"
    assert state.lifecycle_phase == "uninitialized"
    assert state.required_checks == {}
    assert state.readiness_marked_at is None


def test_compliance_replay_is_deterministic_for_happy_path() -> None:
    stream_id = "compliance:app-c-002"
    events = [
        build_stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=COMPLIANCE_RECORD_INITIALIZED,
            payload={"application_id": "app-c-002"},
        ),
        build_stored_event(
            stream_id=stream_id,
            stream_position=2,
            event_type=COMPLIANCE_CHECK_RECORDED,
            payload={
                "application_id": "app-c-002",
                "check_name": "kyc",
                "outcome": "pass",
                "details": {"provider": "internal"},
            },
        ),
        build_stored_event(
            stream_id=stream_id,
            stream_position=3,
            event_type=COMPLIANCE_READINESS_MARKED,
            payload={"application_id": "app-c-002", "reason": "checks complete"},
        ),
    ]

    state_a = ComplianceRecord.replay("app-c-002", events)
    state_b = ComplianceRecord.replay("app-c-002", events)

    assert state_a == state_b
    assert state_a.lifecycle_phase == "ready"
    assert state_a.required_checks["kyc"] == "pass"
    assert state_a.readiness_reason == "checks complete"


def test_record_check_before_initialization_is_rejected() -> None:
    state = ComplianceRecord.initial("app-c-003")

    try:
        state.decide_record_check(check_name="kyc", outcome="pass")
    except DomainError as exc:
        assert "initialized" in str(exc)
    else:
        raise AssertionError("Expected DomainError for check before initialization")


def test_mark_readiness_requires_non_failing_checks() -> None:
    state = ComplianceRecord(
        application_id="app-c-004",
        initialized=True,
        status="blocked",
        required_checks={"sanctions": "fail"},
    )

    try:
        state.decide_mark_readiness(reason="ready")
    except DomainError as exc:
        assert "failing" in str(exc)
    else:
        raise AssertionError("Expected DomainError for readiness while failing checks exist")


def test_invalid_check_outcome_is_rejected() -> None:
    state = ComplianceRecord(
        application_id="app-c-005",
        initialized=True,
        status="initialized",
        required_checks={},
    )

    try:
        state.decide_record_check(check_name="kyc", outcome="unknown")
    except DomainError as exc:
        assert "outcome" in str(exc)
    else:
        raise AssertionError("Expected DomainError for invalid compliance outcome")


def test_compliance_blocked_state_reflects_failed_check() -> None:
    stream_id = "compliance:app-c-006"
    state = ComplianceRecord.replay(
        "app-c-006",
        [
            build_stored_event(
                stream_id=stream_id,
                stream_position=1,
                event_type=COMPLIANCE_RECORD_INITIALIZED,
                payload={"application_id": "app-c-006"},
            ),
            build_stored_event(
                stream_id=stream_id,
                stream_position=2,
                event_type=COMPLIANCE_CHECK_RECORDED,
                payload={
                    "application_id": "app-c-006",
                    "check_name": "sanctions",
                    "outcome": "fail",
                    "details": {},
                },
            ),
        ],
    )

    assert state.lifecycle_phase == "blocked"
    assert state.required_checks["sanctions"] == "fail"
