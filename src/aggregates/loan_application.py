from __future__ import annotations

from dataclasses import dataclass

from src.models.domain_event_types import (
    LOAN_APPLICATION_SUBMITTED,
    LOAN_CREDIT_ANALYSIS_COMPLETED,
)
from src.models.events import BaseEvent, DomainError, StoredEvent


@dataclass(frozen=True)
class LoanApplication:
    application_id: str
    submitted: bool = False
    credit_analysis_completed: bool = False
    last_credit_result: str | None = None

    @classmethod
    def initial(cls, application_id: str) -> "LoanApplication":
        normalized_application_id = application_id.strip()
        if not normalized_application_id:
            raise DomainError("application_id must not be empty")
        return cls(application_id=normalized_application_id)

    @classmethod
    def replay(cls, application_id: str, events: list[StoredEvent]) -> "LoanApplication":
        state = cls.initial(application_id)
        for event in events:
            state = state.apply(event)
        return state

    def apply(self, event: StoredEvent) -> "LoanApplication":
        if event.event_type == LOAN_APPLICATION_SUBMITTED:
            return self._apply_application_submitted(event)
        if event.event_type == LOAN_CREDIT_ANALYSIS_COMPLETED:
            return self._apply_credit_analysis_completed(event)
        return self

    @property
    def lifecycle_phase(self) -> str:
        if self.credit_analysis_completed:
            return "credit_analysis_completed"
        if self.submitted:
            return "submitted"
        return "initialized"

    def decide_submit(self, *, applicant_id: str, requested_amount: float) -> BaseEvent:
        if self.submitted:
            raise DomainError("loan application is already submitted")

        normalized_applicant_id = applicant_id.strip()
        if not normalized_applicant_id:
            raise DomainError("applicant_id must not be empty")
        if requested_amount <= 0:
            raise DomainError("requested_amount must be > 0")

        return BaseEvent(
            event_type=LOAN_APPLICATION_SUBMITTED,
            event_version=1,
            payload={
                "application_id": self.application_id,
                "applicant_id": normalized_applicant_id,
                "requested_amount": requested_amount,
            },
            metadata={},
        )

    def decide_credit_analysis_completed(self, *, decision: str, score_band: str) -> BaseEvent:
        if not self.submitted:
            raise DomainError("credit analysis completion requires prior submission")
        if self.credit_analysis_completed:
            raise DomainError("credit analysis is already completed")

        normalized_decision = decision.strip()
        normalized_score_band = score_band.strip()
        if not normalized_decision:
            raise DomainError("decision must not be empty")
        if not normalized_score_band:
            raise DomainError("score_band must not be empty")

        return BaseEvent(
            event_type=LOAN_CREDIT_ANALYSIS_COMPLETED,
            event_version=1,
            payload={
                "application_id": self.application_id,
                "decision": normalized_decision,
                "score_band": normalized_score_band,
            },
            metadata={},
        )

    def _apply_application_submitted(self, event: StoredEvent) -> "LoanApplication":
        event_application_id = str(event.payload.get("application_id", "")).strip()
        if event_application_id and event_application_id != self.application_id:
            raise DomainError("application_id mismatch in loan.application_submitted event")

        return LoanApplication(
            application_id=self.application_id,
            submitted=True,
            credit_analysis_completed=self.credit_analysis_completed,
            last_credit_result=self.last_credit_result,
        )

    def _apply_credit_analysis_completed(self, event: StoredEvent) -> "LoanApplication":
        event_application_id = str(event.payload.get("application_id", "")).strip()
        if event_application_id and event_application_id != self.application_id:
            raise DomainError("application_id mismatch in loan.credit_analysis_completed event")

        decision = str(event.payload.get("decision", "")).strip() or None
        return LoanApplication(
            application_id=self.application_id,
            submitted=self.submitted,
            credit_analysis_completed=True,
            last_credit_result=decision,
        )
