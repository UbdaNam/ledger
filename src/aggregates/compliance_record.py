from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from src.models.domain_event_types import (
    COMPLIANCE_CHECK_RECORDED,
    COMPLIANCE_READINESS_MARKED,
    COMPLIANCE_RECORD_INITIALIZED,
)
from src.models.events import (
    BaseEvent,
    ComplianceCheckRecordedPayload,
    ComplianceReadinessMarkedPayload,
    ComplianceRecordInitializedPayload,
    DomainError,
    StoredEvent,
    parse_payload,
)


@dataclass(frozen=True)
class ComplianceRecord:
    application_id: str
    initialized: bool = False
    status: str = "uninitialized"
    required_checks: dict[str, str] = field(default_factory=dict)
    readiness_marked_at: datetime | None = None
    readiness_reason: str | None = None
    last_event_version: int = 0

    @classmethod
    def initial(cls, application_id: str) -> "ComplianceRecord":
        normalized_application_id = application_id.strip()
        if not normalized_application_id:
            raise DomainError("application_id must not be empty")
        return cls(
            application_id=normalized_application_id,
            initialized=False,
            status="uninitialized",
            required_checks={},
            readiness_marked_at=None,
            readiness_reason=None,
            last_event_version=0,
        )

    @classmethod
    def replay(cls, application_id: str, events: list[StoredEvent]) -> "ComplianceRecord":
        state = cls.initial(application_id)
        for event in events:
            state = state.apply(event)
        return state

    @property
    def lifecycle_phase(self) -> str:
        return self.status

    def apply(self, event: StoredEvent) -> "ComplianceRecord":
        if event.event_type == COMPLIANCE_RECORD_INITIALIZED:
            return self._apply_record_initialized(event)
        if event.event_type == COMPLIANCE_CHECK_RECORDED:
            return self._apply_check_recorded(event)
        if event.event_type == COMPLIANCE_READINESS_MARKED:
            return self._apply_readiness_marked(event)
        return self

    def decide_initialize(self) -> BaseEvent:
        if self.initialized:
            raise DomainError("compliance record is already initialized")

        return BaseEvent(
            event_type=COMPLIANCE_RECORD_INITIALIZED,
            event_version=1,
            payload={"application_id": self.application_id},
            metadata={},
        )

    def decide_record_check(self, *, check_name: str, outcome: str, details: dict | None = None) -> BaseEvent:
        if not self.initialized:
            raise DomainError("compliance record must be initialized before recording checks")
        if self.status == "ready":
            raise DomainError("cannot record compliance checks after readiness is marked")

        normalized_check_name = check_name.strip()
        normalized_outcome = outcome.strip().lower()
        if not normalized_check_name:
            raise DomainError("check_name must not be empty")
        if normalized_outcome not in {"pass", "fail", "waived"}:
            raise DomainError("outcome must be one of ['fail', 'pass', 'waived']")

        return BaseEvent(
            event_type=COMPLIANCE_CHECK_RECORDED,
            event_version=1,
            payload={
                "application_id": self.application_id,
                "check_name": normalized_check_name,
                "outcome": normalized_outcome,
                "details": details or {},
            },
            metadata={},
        )

    def decide_mark_readiness(self, *, reason: str) -> BaseEvent:
        if not self.initialized:
            raise DomainError("compliance record must be initialized before readiness")
        if self.status == "ready":
            raise DomainError("compliance readiness is already marked")

        checks = self.required_checks
        if not checks:
            raise DomainError("cannot mark readiness before required checks are recorded")
        if any(outcome == "fail" for outcome in checks.values()):
            raise DomainError("cannot mark readiness while failing compliance checks exist")
        if any(outcome not in {"pass", "waived"} for outcome in checks.values()):
            raise DomainError("cannot mark readiness with incomplete compliance outcomes")

        normalized_reason = reason.strip()
        if not normalized_reason:
            raise DomainError("reason must not be empty")

        return BaseEvent(
            event_type=COMPLIANCE_READINESS_MARKED,
            event_version=1,
            payload={
                "application_id": self.application_id,
                "reason": normalized_reason,
            },
            metadata={},
        )

    def _apply_record_initialized(self, event: StoredEvent) -> "ComplianceRecord":
        payload = parse_payload(
            ComplianceRecordInitializedPayload,
            event.payload,
            context=COMPLIANCE_RECORD_INITIALIZED,
        )
        if payload.application_id != self.application_id:
            raise DomainError("application_id mismatch in compliance.record_initialized event")

        return ComplianceRecord(
            application_id=self.application_id,
            initialized=True,
            status="initialized",
            required_checks=dict(self.required_checks),
            readiness_marked_at=self.readiness_marked_at,
            readiness_reason=self.readiness_reason,
            last_event_version=event.stream_position,
        )

    def _apply_check_recorded(self, event: StoredEvent) -> "ComplianceRecord":
        payload = parse_payload(
            ComplianceCheckRecordedPayload,
            event.payload,
            context=COMPLIANCE_CHECK_RECORDED,
        )
        if payload.application_id != self.application_id:
            raise DomainError("application_id mismatch in compliance.check_recorded event")

        checks = dict(self.required_checks)
        checks[payload.check_name] = payload.outcome

        status = "checks_recorded"
        if any(outcome == "fail" for outcome in checks.values()):
            status = "blocked"

        return ComplianceRecord(
            application_id=self.application_id,
            initialized=self.initialized,
            status=status,
            required_checks=checks,
            readiness_marked_at=self.readiness_marked_at,
            readiness_reason=self.readiness_reason,
            last_event_version=event.stream_position,
        )

    def _apply_readiness_marked(self, event: StoredEvent) -> "ComplianceRecord":
        payload = parse_payload(
            ComplianceReadinessMarkedPayload,
            event.payload,
            context=COMPLIANCE_READINESS_MARKED,
        )
        if payload.application_id != self.application_id:
            raise DomainError("application_id mismatch in compliance.readiness_marked event")

        return ComplianceRecord(
            application_id=self.application_id,
            initialized=self.initialized,
            status="ready",
            required_checks=dict(self.required_checks),
            readiness_marked_at=event.recorded_at,
            readiness_reason=payload.reason,
            last_event_version=event.stream_position,
        )
