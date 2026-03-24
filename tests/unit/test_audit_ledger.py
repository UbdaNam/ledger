from __future__ import annotations

from src.aggregates.audit_ledger import AuditLedger
from src.models.domain_event_types import (
    AUDIT_ENTRY_RECORDED,
    AUDIT_LEDGER_INITIALIZED,
    AUDIT_LINK_CHAIN_EXTENDED,
)
from src.models.events import DomainError
from tests.fixtures.domain_events import build_stored_event


def test_audit_replay_empty_stream_returns_initial_state() -> None:
    state = AuditLedger.replay("ledger-001", [])

    assert state.audit_ledger_id == "ledger-001"
    assert state.initialized is False
    assert state.lifecycle_phase == "uninitialized"
    assert state.entry_count == 0


def test_audit_replay_is_deterministic_with_link_chain() -> None:
    stream_id = "audit:ledger-002"
    events = [
        build_stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=AUDIT_LEDGER_INITIALIZED,
            payload={"audit_ledger_id": "ledger-002"},
        ),
        build_stored_event(
            stream_id=stream_id,
            stream_position=2,
            event_type=AUDIT_ENTRY_RECORDED,
            payload={
                "audit_ledger_id": "ledger-002",
                "action_type": "compliance_check_recorded",
                "actor_type": "system",
                "action_payload": {"check": "kyc"},
                "linked_stream_id": "compliance:app-1",
                "linked_event_reference": "compliance:app-1#2",
            },
        ).model_copy(update={"metadata": {"correlation_id": "corr-1", "causation_id": "cause-1"}}),
        build_stored_event(
            stream_id=stream_id,
            stream_position=3,
            event_type=AUDIT_LINK_CHAIN_EXTENDED,
            payload={
                "audit_ledger_id": "ledger-002",
                "linked_stream_id": "loan:app-1",
                "linked_event_reference": "loan:app-1#5",
            },
        ).model_copy(update={"metadata": {"correlation_id": "corr-1", "causation_id": "cause-2"}}),
    ]

    state_a = AuditLedger.replay("ledger-002", events)
    state_b = AuditLedger.replay("ledger-002", events)

    assert state_a == state_b
    assert state_a.lifecycle_phase == "active"
    assert state_a.entry_count == 1
    assert state_a.last_correlation_id == "corr-1"
    assert state_a.link_chain == (("loan:app-1", "loan:app-1#5"),)


def test_record_entry_before_initialization_is_rejected() -> None:
    state = AuditLedger.initial("ledger-003")

    try:
        state.decide_record_entry(
            action_type="check",
            actor_type="system",
            action_payload={"k": "v"},
        )
    except DomainError as exc:
        assert "initialized" in str(exc)
    else:
        raise AssertionError("Expected DomainError for recording before initialization")


def test_orphan_entry_without_trace_or_link_is_rejected_on_replay() -> None:
    stream_id = "audit:ledger-004"
    events = [
        build_stored_event(
            stream_id=stream_id,
            stream_position=1,
            event_type=AUDIT_LEDGER_INITIALIZED,
            payload={"audit_ledger_id": "ledger-004"},
        ),
        build_stored_event(
            stream_id=stream_id,
            stream_position=2,
            event_type=AUDIT_ENTRY_RECORDED,
            payload={
                "audit_ledger_id": "ledger-004",
                "action_type": "check",
                "actor_type": "system",
                "action_payload": {"k": "v"},
                "linked_stream_id": None,
                "linked_event_reference": None,
            },
        ).model_copy(update={"metadata": {}}),
    ]

    try:
        AuditLedger.replay("ledger-004", events)
    except DomainError as exc:
        assert "requires trace metadata" in str(exc)
    else:
        raise AssertionError("Expected DomainError for orphaned audit entry")


def test_duplicate_link_chain_item_is_rejected() -> None:
    state = AuditLedger(
        audit_ledger_id="ledger-005",
        initialized=True,
        lifecycle_phase="active",
        entries=(),
        link_chain=(("loan:app-9", "loan:app-9#3"),),
    )

    duplicate_link_event = build_stored_event(
        stream_id="audit:ledger-005",
        stream_position=2,
        event_type=AUDIT_LINK_CHAIN_EXTENDED,
        payload={
            "audit_ledger_id": "ledger-005",
            "linked_stream_id": "loan:app-9",
            "linked_event_reference": "loan:app-9#3",
        },
    )

    try:
        state.apply(duplicate_link_event)
    except DomainError as exc:
        assert "already contains" in str(exc)
    else:
        raise AssertionError("Expected DomainError for duplicate link-chain extension")
