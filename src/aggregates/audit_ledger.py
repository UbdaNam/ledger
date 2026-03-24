from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from src.models.domain_event_types import (
    AUDIT_ENTRY_RECORDED,
    AUDIT_LEDGER_INITIALIZED,
    AUDIT_LINK_CHAIN_EXTENDED,
)
from src.models.events import (
    CAUSATION_ID_KEY,
    CORRELATION_ID_KEY,
    AuditEntryRecordedPayload,
    AuditLedgerInitializedPayload,
    AuditLinkChainExtendedPayload,
    BaseEvent,
    DomainError,
    StoredEvent,
    parse_payload,
)


@dataclass(frozen=True)
class AuditEntry:
    entry_id: str
    action_type: str
    actor_type: str
    action_payload: dict[str, Any]
    recorded_at: datetime
    correlation_id: str | None = None
    causation_id: str | None = None
    linked_stream_id: str | None = None
    linked_event_reference: str | None = None


@dataclass(frozen=True)
class AuditLedger:
    audit_ledger_id: str
    initialized: bool = False
    lifecycle_phase: str = "uninitialized"
    entries: tuple[AuditEntry, ...] = ()
    link_chain: tuple[tuple[str, str], ...] = ()
    last_correlation_id: str | None = None
    last_causation_id: str | None = None
    last_event_version: int = 0

    @classmethod
    def initial(cls, audit_ledger_id: str) -> "AuditLedger":
        normalized_ledger_id = audit_ledger_id.strip()
        if not normalized_ledger_id:
            raise DomainError("audit_ledger_id must not be empty")
        return cls(
            audit_ledger_id=normalized_ledger_id,
            initialized=False,
            lifecycle_phase="uninitialized",
            entries=(),
            link_chain=(),
            last_correlation_id=None,
            last_causation_id=None,
            last_event_version=0,
        )

    @classmethod
    def replay(cls, audit_ledger_id: str, events: list[StoredEvent]) -> "AuditLedger":
        state = cls.initial(audit_ledger_id)
        for event in events:
            state = state.apply(event)
        return state

    @property
    def entry_count(self) -> int:
        return len(self.entries)

    def apply(self, event: StoredEvent) -> "AuditLedger":
        if event.event_type == AUDIT_LEDGER_INITIALIZED:
            return self._apply_initialized(event)
        if event.event_type == AUDIT_ENTRY_RECORDED:
            return self._apply_entry_recorded(event)
        if event.event_type == AUDIT_LINK_CHAIN_EXTENDED:
            return self._apply_link_chain_extended(event)
        return self

    def decide_initialize(self) -> BaseEvent:
        if self.initialized:
            raise DomainError("audit ledger is already initialized")
        return BaseEvent(
            event_type=AUDIT_LEDGER_INITIALIZED,
            event_version=1,
            payload={"audit_ledger_id": self.audit_ledger_id},
            metadata={},
        )

    def decide_record_entry(
        self,
        *,
        action_type: str,
        actor_type: str,
        action_payload: dict[str, Any],
        linked_stream_id: str | None = None,
        linked_event_reference: str | None = None,
    ) -> BaseEvent:
        if not self.initialized:
            raise DomainError("audit ledger must be initialized before recording entries")

        normalized_action_type = action_type.strip()
        normalized_actor_type = actor_type.strip()
        normalized_linked_stream_id = linked_stream_id.strip() if linked_stream_id else None
        normalized_linked_event_reference = linked_event_reference.strip() if linked_event_reference else None

        if not normalized_action_type:
            raise DomainError("action_type must not be empty")
        if not normalized_actor_type:
            raise DomainError("actor_type must not be empty")

        return BaseEvent(
            event_type=AUDIT_ENTRY_RECORDED,
            event_version=1,
            payload={
                "audit_ledger_id": self.audit_ledger_id,
                "action_type": normalized_action_type,
                "actor_type": normalized_actor_type,
                "action_payload": dict(action_payload),
                "linked_stream_id": normalized_linked_stream_id,
                "linked_event_reference": normalized_linked_event_reference,
            },
            metadata={},
        )

    def decide_extend_link_chain(self, *, linked_stream_id: str, linked_event_reference: str) -> BaseEvent:
        if not self.initialized:
            raise DomainError("audit ledger must be initialized before extending link chain")

        normalized_linked_stream_id = linked_stream_id.strip()
        normalized_linked_event_reference = linked_event_reference.strip()
        if not normalized_linked_stream_id:
            raise DomainError("linked_stream_id must not be empty")
        if not normalized_linked_event_reference:
            raise DomainError("linked_event_reference must not be empty")

        return BaseEvent(
            event_type=AUDIT_LINK_CHAIN_EXTENDED,
            event_version=1,
            payload={
                "audit_ledger_id": self.audit_ledger_id,
                "linked_stream_id": normalized_linked_stream_id,
                "linked_event_reference": normalized_linked_event_reference,
            },
            metadata={},
        )

    def _apply_initialized(self, event: StoredEvent) -> "AuditLedger":
        payload = parse_payload(
            AuditLedgerInitializedPayload,
            event.payload,
            context=AUDIT_LEDGER_INITIALIZED,
        )
        if payload.audit_ledger_id != self.audit_ledger_id:
            raise DomainError("audit_ledger_id mismatch in audit.ledger_initialized event")

        return AuditLedger(
            audit_ledger_id=self.audit_ledger_id,
            initialized=True,
            lifecycle_phase="initialized",
            entries=self.entries,
            link_chain=self.link_chain,
            last_correlation_id=self.last_correlation_id,
            last_causation_id=self.last_causation_id,
            last_event_version=event.stream_position,
        )

    def _apply_entry_recorded(self, event: StoredEvent) -> "AuditLedger":
        payload = parse_payload(
            AuditEntryRecordedPayload,
            event.payload,
            context=AUDIT_ENTRY_RECORDED,
        )
        if payload.audit_ledger_id != self.audit_ledger_id:
            raise DomainError("audit_ledger_id mismatch in audit.entry_recorded event")

        correlation_id = str(event.metadata.get(CORRELATION_ID_KEY, "")).strip() or None
        causation_id = str(event.metadata.get(CAUSATION_ID_KEY, "")).strip() or None
        linked_stream_id = payload.linked_stream_id.strip() if payload.linked_stream_id else None
        linked_event_reference = payload.linked_event_reference.strip() if payload.linked_event_reference else None

        has_trace_anchor = bool(correlation_id or causation_id)
        has_link_ref = bool(linked_stream_id and linked_event_reference)
        if not has_trace_anchor and not has_link_ref:
            raise DomainError("audit.entry_recorded requires trace metadata or explicit linked reference")

        entry = AuditEntry(
            entry_id=str(event.event_id),
            action_type=payload.action_type,
            actor_type=payload.actor_type,
            action_payload=dict(payload.action_payload),
            recorded_at=event.recorded_at,
            correlation_id=correlation_id,
            causation_id=causation_id,
            linked_stream_id=linked_stream_id,
            linked_event_reference=linked_event_reference,
        )

        return AuditLedger(
            audit_ledger_id=self.audit_ledger_id,
            initialized=self.initialized,
            lifecycle_phase="active",
            entries=(*self.entries, entry),
            link_chain=self.link_chain,
            last_correlation_id=correlation_id,
            last_causation_id=causation_id,
            last_event_version=event.stream_position,
        )

    def _apply_link_chain_extended(self, event: StoredEvent) -> "AuditLedger":
        payload = parse_payload(
            AuditLinkChainExtendedPayload,
            event.payload,
            context=AUDIT_LINK_CHAIN_EXTENDED,
        )
        if payload.audit_ledger_id != self.audit_ledger_id:
            raise DomainError("audit_ledger_id mismatch in audit.link_chain_extended event")

        link_item = (payload.linked_stream_id, payload.linked_event_reference)
        if link_item in self.link_chain:
            raise DomainError("audit link chain already contains the provided link")

        correlation_id = str(event.metadata.get(CORRELATION_ID_KEY, "")).strip() or None
        causation_id = str(event.metadata.get(CAUSATION_ID_KEY, "")).strip() or None

        return AuditLedger(
            audit_ledger_id=self.audit_ledger_id,
            initialized=self.initialized,
            lifecycle_phase="active",
            entries=self.entries,
            link_chain=(*self.link_chain, link_item),
            last_correlation_id=correlation_id,
            last_causation_id=causation_id,
            last_event_version=event.stream_position,
        )
