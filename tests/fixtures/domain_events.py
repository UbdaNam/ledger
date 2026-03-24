from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from src.models.domain_event_types import (
    AUDIT_ENTRY_RECORDED,
    AUDIT_LEDGER_INITIALIZED,
    AUDIT_LINK_CHAIN_EXTENDED,
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_READINESS_MARKED,
    COMPLIANCE_RECORD_INITIALIZED,
    LOAN_APPLICATION_SUBMITTED,
)
from src.models.events import BaseEvent, StoredEvent


def build_stored_event(*, stream_id: str, stream_position: int, event_type: str, payload: dict) -> StoredEvent:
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


def build_base_event(*, event_type: str, payload: dict, metadata: dict | None = None) -> BaseEvent:
    return BaseEvent(
        event_type=event_type,
        event_version=1,
        payload=payload,
        metadata=metadata or {},
    )


def build_loan_submission_seed_event(*, application_id: str, applicant_id: str = "seed-applicant") -> BaseEvent:
    normalized_application_id = application_id.strip()
    if not normalized_application_id:
        raise RuntimeError("application_id must not be empty")

    return build_base_event(
        event_type=LOAN_APPLICATION_SUBMITTED,
        payload={
            "application_id": normalized_application_id,
            "applicant_id": applicant_id,
            "requested_amount": 1.0,
        },
    )


def build_compliance_initialized_event(*, application_id: str, metadata: dict | None = None) -> BaseEvent:
    return build_base_event(
        event_type=COMPLIANCE_RECORD_INITIALIZED,
        payload={"application_id": application_id.strip()},
        metadata=metadata,
    )


def build_compliance_check_event(
    *,
    application_id: str,
    check_name: str,
    outcome: str,
    details: dict | None = None,
    metadata: dict | None = None,
) -> BaseEvent:
    return build_base_event(
        event_type=COMPLIANCE_CHECK_RECORDED,
        payload={
            "application_id": application_id.strip(),
            "check_name": check_name,
            "outcome": outcome,
            "details": details or {},
        },
        metadata=metadata,
    )


def build_compliance_readiness_event(*, application_id: str, reason: str, metadata: dict | None = None) -> BaseEvent:
    return build_base_event(
        event_type=COMPLIANCE_READINESS_MARKED,
        payload={"application_id": application_id.strip(), "reason": reason},
        metadata=metadata,
    )


def build_audit_initialized_event(*, audit_ledger_id: str, metadata: dict | None = None) -> BaseEvent:
    return build_base_event(
        event_type=AUDIT_LEDGER_INITIALIZED,
        payload={"audit_ledger_id": audit_ledger_id.strip()},
        metadata=metadata,
    )


def build_audit_entry_event(
    *,
    audit_ledger_id: str,
    action_type: str,
    actor_type: str,
    action_payload: dict,
    linked_stream_id: str | None = None,
    linked_event_reference: str | None = None,
    metadata: dict | None = None,
) -> BaseEvent:
    return build_base_event(
        event_type=AUDIT_ENTRY_RECORDED,
        payload={
            "audit_ledger_id": audit_ledger_id.strip(),
            "action_type": action_type,
            "actor_type": actor_type,
            "action_payload": action_payload,
            "linked_stream_id": linked_stream_id,
            "linked_event_reference": linked_event_reference,
        },
        metadata=metadata,
    )


def build_audit_link_extended_event(
    *,
    audit_ledger_id: str,
    linked_stream_id: str,
    linked_event_reference: str,
    metadata: dict | None = None,
) -> BaseEvent:
    return build_base_event(
        event_type=AUDIT_LINK_CHAIN_EXTENDED,
        payload={
            "audit_ledger_id": audit_ledger_id.strip(),
            "linked_stream_id": linked_stream_id,
            "linked_event_reference": linked_event_reference,
        },
        metadata=metadata,
    )
