from __future__ import annotations

from dataclasses import dataclass

from src.event_store import EventStore
from src.models.domain_event_types import (
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_READINESS_MARKED,
    COMPLIANCE_RECORD_INITIALIZED,
    LOAN_APPLICATION_SUBMITTED,
    LOAN_CREDIT_ANALYSIS_COMPLETED,
)
from src.models.events import (
    CAUSATION_ID_KEY,
    CORRELATION_ID_KEY,
    ComplianceCheckRecordedPayload,
    ComplianceReadinessMarkedPayload,
    ComplianceRecordInitializedPayload,
    DomainError,
    StoredEvent,
    parse_payload,
)


@dataclass(frozen=True)
class ApplicationSummaryPatch:
    application_id: str
    submitted: bool | None = None
    credit_analysis_completed: bool | None = None
    last_credit_decision: str | None = None
    compliance_status: str | None = None
    compliance_ready: bool | None = None
    correlation_id: str | None = None
    causation_id: str | None = None
    global_position: int = 0


class ApplicationSummaryProjection:
    projection_name = "projection:application_summary"

    def map_event(self, event: StoredEvent) -> ApplicationSummaryPatch | None:
        correlation_id = str(event.metadata.get(CORRELATION_ID_KEY, "")).strip() or None
        causation_id = str(event.metadata.get(CAUSATION_ID_KEY, "")).strip() or None

        if event.event_type == LOAN_APPLICATION_SUBMITTED:
            application_id = str(event.payload.get("application_id", "")).strip()
            if not application_id:
                raise DomainError("loan.application_submitted missing application_id")
            return ApplicationSummaryPatch(
                application_id=application_id,
                submitted=True,
                credit_analysis_completed=False,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == LOAN_CREDIT_ANALYSIS_COMPLETED:
            application_id = str(event.payload.get("application_id", "")).strip()
            if not application_id:
                raise DomainError("loan.credit_analysis_completed missing application_id")
            decision = str(event.payload.get("decision", "")).strip() or None
            return ApplicationSummaryPatch(
                application_id=application_id,
                credit_analysis_completed=True,
                last_credit_decision=decision,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        if event.event_type == COMPLIANCE_RECORD_INITIALIZED:
            payload = parse_payload(
                ComplianceRecordInitializedPayload,
                event.payload,
                context=COMPLIANCE_RECORD_INITIALIZED,
            )
            return ApplicationSummaryPatch(
                application_id=payload.application_id,
                compliance_status="initialized",
                compliance_ready=False,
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
            return ApplicationSummaryPatch(
                application_id=payload.application_id,
                compliance_status=status,
                compliance_ready=False,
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
            return ApplicationSummaryPatch(
                application_id=payload.application_id,
                compliance_status="ready",
                compliance_ready=True,
                correlation_id=correlation_id,
                causation_id=causation_id,
                global_position=event.global_position,
            )

        return None

    async def apply_event(self, event_store: EventStore, event: StoredEvent) -> bool:
        patch = self.map_event(event)
        if patch is None:
            return False

        has_submitted = patch.submitted is not None
        has_credit_analysis_completed = patch.credit_analysis_completed is not None
        has_compliance_ready = patch.compliance_ready is not None

        await event_store.execute(
            """
            INSERT INTO application_summary_projection (
                application_id,
                submitted,
                credit_analysis_completed,
                last_credit_decision,
                compliance_status,
                compliance_ready,
                last_correlation_id,
                last_causation_id,
                last_event_global_position
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (application_id)
            DO UPDATE
            SET submitted = CASE
                    WHEN $10 THEN EXCLUDED.submitted
                    ELSE application_summary_projection.submitted
                END,
                credit_analysis_completed = CASE
                    WHEN $11 THEN EXCLUDED.credit_analysis_completed
                    ELSE application_summary_projection.credit_analysis_completed
                END,
                last_credit_decision = COALESCE(
                    EXCLUDED.last_credit_decision,
                    application_summary_projection.last_credit_decision
                ),
                compliance_status = CASE
                    WHEN application_summary_projection.compliance_status = 'blocked'
                        AND EXCLUDED.compliance_status = 'checks_recorded'
                    THEN application_summary_projection.compliance_status
                    ELSE COALESCE(EXCLUDED.compliance_status, application_summary_projection.compliance_status)
                END,
                compliance_ready = CASE
                    WHEN $12 THEN EXCLUDED.compliance_ready
                    ELSE application_summary_projection.compliance_ready
                END,
                last_correlation_id = COALESCE(
                    EXCLUDED.last_correlation_id,
                    application_summary_projection.last_correlation_id
                ),
                last_causation_id = COALESCE(
                    EXCLUDED.last_causation_id,
                    application_summary_projection.last_causation_id
                ),
                last_event_global_position = EXCLUDED.last_event_global_position
            WHERE application_summary_projection.last_event_global_position < EXCLUDED.last_event_global_position
            """,
            patch.application_id,
            patch.submitted if patch.submitted is not None else False,
            patch.credit_analysis_completed if patch.credit_analysis_completed is not None else False,
            patch.last_credit_decision,
            patch.compliance_status,
            patch.compliance_ready if patch.compliance_ready is not None else False,
            patch.correlation_id,
            patch.causation_id,
            patch.global_position,
            has_submitted,
            has_credit_analysis_completed,
            has_compliance_ready,
        )
        return True

    async def reset(self, event_store: EventStore) -> None:
        await event_store.execute("TRUNCATE TABLE application_summary_projection")
