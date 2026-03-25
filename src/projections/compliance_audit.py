from __future__ import annotations

from dataclasses import dataclass

from src.event_store import EventStore
from src.models.domain_event_types import (
    AUDIT_ENTRY_RECORDED,
    AUDIT_LEDGER_INITIALIZED,
    AUDIT_LINK_CHAIN_EXTENDED,
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_READINESS_MARKED,
    COMPLIANCE_RECORD_INITIALIZED,
)
from src.models.events import (
    CAUSATION_ID_KEY,
    CORRELATION_ID_KEY,
    AuditEntryRecordedPayload,
    AuditLedgerInitializedPayload,
    AuditLinkChainExtendedPayload,
    ComplianceCheckRecordedPayload,
    ComplianceReadinessMarkedPayload,
    ComplianceRecordInitializedPayload,
    StoredEvent,
    parse_payload,
)


@dataclass(frozen=True)
class ComplianceAuditPatch:
    view_id: str
    application_id: str | None = None
    audit_ledger_id: str | None = None
    compliance_status: str | None = None
    readiness_reason: str | None = None
    audit_entry_increment: int = 0
    latest_linked_stream_id: str | None = None
    latest_linked_event_reference: str | None = None
    correlation_id: str | None = None
    causation_id: str | None = None
    global_position: int = 0


class ComplianceAuditProjection:
    projection_name = "projection:compliance_audit"

    def map_event(self, event: StoredEvent) -> ComplianceAuditPatch | None:
        correlation_id = str(event.metadata.get(CORRELATION_ID_KEY, "")).strip() or None
        causation_id = str(event.metadata.get(CAUSATION_ID_KEY, "")).strip() or None

        if event.event_type == COMPLIANCE_RECORD_INITIALIZED:
            payload = parse_payload(
                ComplianceRecordInitializedPayload,
                event.payload,
                context=COMPLIANCE_RECORD_INITIALIZED,
            )
            return ComplianceAuditPatch(
                view_id=f"app:{payload.application_id}",
                application_id=payload.application_id,
                compliance_status="initialized",
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == COMPLIANCE_CHECK_RECORDED:
            payload = parse_payload(
                ComplianceCheckRecordedPayload,
                event.payload,
                context=COMPLIANCE_CHECK_RECORDED,
            )
            status = "blocked" if payload.outcome == "fail" else "checks_recorded"
            return ComplianceAuditPatch(
                view_id=f"app:{payload.application_id}",
                application_id=payload.application_id,
                compliance_status=status,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == COMPLIANCE_READINESS_MARKED:
            payload = parse_payload(
                ComplianceReadinessMarkedPayload,
                event.payload,
                context=COMPLIANCE_READINESS_MARKED,
            )
            return ComplianceAuditPatch(
                view_id=f"app:{payload.application_id}",
                application_id=payload.application_id,
                compliance_status="ready",
                readiness_reason=payload.reason,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == AUDIT_LEDGER_INITIALIZED:
            payload = parse_payload(
                AuditLedgerInitializedPayload,
                event.payload,
                context=AUDIT_LEDGER_INITIALIZED,
            )
            return ComplianceAuditPatch(
                view_id=f"audit:{payload.audit_ledger_id}",
                audit_ledger_id=payload.audit_ledger_id,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == AUDIT_ENTRY_RECORDED:
            payload = parse_payload(
                AuditEntryRecordedPayload,
                event.payload,
                context=AUDIT_ENTRY_RECORDED,
            )
            app_id = str(payload.action_payload.get("application_id", "")).strip() or None
            return ComplianceAuditPatch(
                view_id=f"audit:{payload.audit_ledger_id}",
                application_id=app_id,
                audit_ledger_id=payload.audit_ledger_id,
                audit_entry_increment=1,
                latest_linked_stream_id=payload.linked_stream_id,
                latest_linked_event_reference=payload.linked_event_reference,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == AUDIT_LINK_CHAIN_EXTENDED:
            payload = parse_payload(
                AuditLinkChainExtendedPayload,
                event.payload,
                context=AUDIT_LINK_CHAIN_EXTENDED,
            )
            return ComplianceAuditPatch(
                view_id=f"audit:{payload.audit_ledger_id}",
                audit_ledger_id=payload.audit_ledger_id,
                latest_linked_stream_id=payload.linked_stream_id,
                latest_linked_event_reference=payload.linked_event_reference,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        return None

    async def apply_event(self, event_store: EventStore, event: StoredEvent) -> bool:
        patch = self.map_event(event)
        if patch is None:
            return False

        await event_store.execute(
            """
            INSERT INTO compliance_audit_projection (
                view_id,
                application_id,
                audit_ledger_id,
                compliance_status,
                readiness_reason,
                audit_entry_count,
                latest_linked_stream_id,
                latest_linked_event_reference,
                last_correlation_id,
                last_causation_id,
                last_event_global_position
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            ON CONFLICT (view_id)
            DO UPDATE
            SET application_id = COALESCE(EXCLUDED.application_id, compliance_audit_projection.application_id),
                audit_ledger_id = COALESCE(EXCLUDED.audit_ledger_id, compliance_audit_projection.audit_ledger_id),
                compliance_status = CASE
                    WHEN compliance_audit_projection.compliance_status = 'blocked'
                        AND EXCLUDED.compliance_status = 'checks_recorded'
                    THEN compliance_audit_projection.compliance_status
                    ELSE COALESCE(EXCLUDED.compliance_status, compliance_audit_projection.compliance_status)
                END,
                readiness_reason = COALESCE(EXCLUDED.readiness_reason, compliance_audit_projection.readiness_reason),
                audit_entry_count = compliance_audit_projection.audit_entry_count + EXCLUDED.audit_entry_count,
                latest_linked_stream_id = COALESCE(
                    EXCLUDED.latest_linked_stream_id,
                    compliance_audit_projection.latest_linked_stream_id
                ),
                latest_linked_event_reference = COALESCE(
                    EXCLUDED.latest_linked_event_reference,
                    compliance_audit_projection.latest_linked_event_reference
                ),
                last_correlation_id = COALESCE(EXCLUDED.last_correlation_id, compliance_audit_projection.last_correlation_id),
                last_causation_id = COALESCE(EXCLUDED.last_causation_id, compliance_audit_projection.last_causation_id),
                last_event_global_position = EXCLUDED.last_event_global_position
            WHERE compliance_audit_projection.last_event_global_position < EXCLUDED.last_event_global_position
            """,
            patch.view_id,
            patch.application_id,
            patch.audit_ledger_id,
            patch.compliance_status,
            patch.readiness_reason,
            patch.audit_entry_increment,
            patch.latest_linked_stream_id,
            patch.latest_linked_event_reference,
            patch.correlation_id,
            patch.causation_id,
            patch.global_position,
        )
        return True

    async def reset(self, event_store: EventStore) -> None:
        await event_store.execute("TRUNCATE TABLE compliance_audit_projection")
