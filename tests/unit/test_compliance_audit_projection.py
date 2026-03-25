from __future__ import annotations

from src.models.domain_event_types import (
    AUDIT_ENTRY_RECORDED,
    AUDIT_LEDGER_INITIALIZED,
    AUDIT_LINK_CHAIN_EXTENDED,
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_RECORD_INITIALIZED,
)
from src.projections.compliance_audit import ComplianceAuditProjection
from tests.fixtures.domain_events import build_stored_event


def test_compliance_audit_maps_compliance_and_audit_events() -> None:
    projection = ComplianceAuditProjection()

    init_patch = projection.map_event(
        build_stored_event(
            stream_id="compliance:app-7",
            stream_position=1,
            event_type=COMPLIANCE_RECORD_INITIALIZED,
            payload={"application_id": "app-7"},
        )
    )
    assert init_patch is not None
    assert init_patch.view_id == "app:app-7"
    assert init_patch.compliance_status == "initialized"

    blocked_patch = projection.map_event(
        build_stored_event(
            stream_id="compliance:app-7",
            stream_position=2,
            event_type=COMPLIANCE_CHECK_RECORDED,
            payload={"application_id": "app-7", "check_name": "sanctions", "outcome": "fail", "details": {}},
        )
    )
    assert blocked_patch is not None
    assert blocked_patch.compliance_status == "blocked"

    audit_init_patch = projection.map_event(
        build_stored_event(
            stream_id="audit:ledger-1",
            stream_position=1,
            event_type=AUDIT_LEDGER_INITIALIZED,
            payload={"audit_ledger_id": "ledger-1"},
        )
    )
    assert audit_init_patch is not None
    assert audit_init_patch.view_id == "audit:ledger-1"

    entry_patch = projection.map_event(
        build_stored_event(
            stream_id="audit:ledger-1",
            stream_position=2,
            event_type=AUDIT_ENTRY_RECORDED,
            payload={
                "audit_ledger_id": "ledger-1",
                "action_type": "recorded",
                "actor_type": "system",
                "action_payload": {"application_id": "app-7"},
                "linked_stream_id": "compliance:app-7",
                "linked_event_reference": "compliance:app-7#2",
            },
        ),
    )
    assert entry_patch is not None
    assert entry_patch.audit_entry_increment == 1
    assert entry_patch.application_id == "app-7"

    link_patch = projection.map_event(
        build_stored_event(
            stream_id="audit:ledger-1",
            stream_position=3,
            event_type=AUDIT_LINK_CHAIN_EXTENDED,
            payload={
                "audit_ledger_id": "ledger-1",
                "linked_stream_id": "loan:app-7",
                "linked_event_reference": "loan:app-7#4",
            },
        )
    )
    assert link_patch is not None
    assert link_patch.latest_linked_stream_id == "loan:app-7"


def test_compliance_audit_ignores_unknown_event() -> None:
    projection = ComplianceAuditProjection()

    patch = projection.map_event(
        build_stored_event(
            stream_id="audit:ledger-x",
            stream_position=1,
            event_type="unknown.event",
            payload={"audit_ledger_id": "ledger-x"},
        )
    )
    assert patch is None
