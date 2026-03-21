from __future__ import annotations

from dataclasses import dataclass

from src.models.events import BaseEvent, DomainError, StoredEvent


AGENT_SESSION_CONTEXT_LOADED = "agent.session_context_loaded"
AGENT_CREDIT_ANALYSIS_COMPLETED = "agent.credit_analysis_completed"


@dataclass(frozen=True)
class AgentSession:
    session_id: str
    context_loaded: bool = False
    credit_analysis_completed: bool = False

    @classmethod
    def initial(cls, session_id: str) -> "AgentSession":
        normalized_session_id = session_id.strip()
        if not normalized_session_id:
            raise DomainError("session_id must not be empty")
        return cls(session_id=normalized_session_id)

    @classmethod
    def replay(cls, session_id: str, events: list[StoredEvent]) -> "AgentSession":
        state = cls.initial(session_id)
        for event in events:
            state = state.apply(event)
        return state

    def apply(self, event: StoredEvent) -> "AgentSession":
        if event.event_type == AGENT_SESSION_CONTEXT_LOADED:
            return self._apply_context_loaded(event)
        if event.event_type == AGENT_CREDIT_ANALYSIS_COMPLETED:
            return self._apply_credit_analysis_completed(event)
        return self

    def ensure_context_first_completion_allowed(self) -> None:
        if not self.context_loaded:
            raise DomainError("session context must be loaded before credit analysis completion")
        if self.credit_analysis_completed:
            raise DomainError("session credit analysis completion is already recorded")

    def new_credit_analysis_completed_event(self, *, application_id: str, decision: str) -> BaseEvent:
        normalized_application_id = application_id.strip()
        normalized_decision = decision.strip()

        if not normalized_application_id:
            raise DomainError("application_id must not be empty")
        if not normalized_decision:
            raise DomainError("decision must not be empty")

        return BaseEvent(
            event_type=AGENT_CREDIT_ANALYSIS_COMPLETED,
            event_version=1,
            payload={
                "session_id": self.session_id,
                "application_id": normalized_application_id,
                "decision": normalized_decision,
            },
            metadata={},
        )

    def _apply_context_loaded(self, event: StoredEvent) -> "AgentSession":
        event_session_id = str(event.payload.get("session_id", "")).strip()
        if event_session_id and event_session_id != self.session_id:
            raise DomainError("session_id mismatch in agent.session_context_loaded event")

        return AgentSession(
            session_id=self.session_id,
            context_loaded=True,
            credit_analysis_completed=self.credit_analysis_completed,
        )

    def _apply_credit_analysis_completed(self, event: StoredEvent) -> "AgentSession":
        event_session_id = str(event.payload.get("session_id", "")).strip()
        if event_session_id and event_session_id != self.session_id:
            raise DomainError("session_id mismatch in agent.credit_analysis_completed event")

        return AgentSession(
            session_id=self.session_id,
            context_loaded=self.context_loaded,
            credit_analysis_completed=True,
        )
