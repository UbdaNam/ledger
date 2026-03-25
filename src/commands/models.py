from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4


@dataclass(frozen=True)
class SubmitApplicationCommand:
    application_id: str
    applicant_id: str
    requested_amount: float
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class CreditAnalysisCompletedCommand:
    application_id: str
    session_id: str
    decision: str
    score_band: str
    model_version: str | None = None
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class InitializeComplianceRecordCommand:
    application_id: str
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class RecordComplianceCheckCommand:
    application_id: str
    check_name: str
    outcome: str
    details: dict[str, object] | None = None
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class MarkComplianceReadinessCommand:
    application_id: str
    reason: str
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class InitializeAuditLedgerCommand:
    audit_ledger_id: str
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class RecordAuditEntryCommand:
    audit_ledger_id: str
    action_type: str
    actor_type: str
    action_payload: dict[str, object]
    linked_stream_id: str | None = None
    linked_event_reference: str | None = None
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class ExtendAuditLinkChainCommand:
    audit_ledger_id: str
    linked_stream_id: str
    linked_event_reference: str
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class StartAgentSessionCommand:
    session_id: str
    context_source: str
    model_version: str | None = None
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class RecordFraudScreeningCommand:
    application_id: str
    outcome: str
    details: dict[str, object] | None = None
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class GenerateDecisionCommand:
    application_id: str
    reason: str
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class RecordHumanReviewCommand:
    application_id: str
    reviewer_id: str
    review_outcome: str
    notes: str | None = None
    audit_ledger_id: str | None = None
    command_id: str = field(default_factory=lambda: str(uuid4()))
    correlation_id: str | None = None
    causation_id: str | None = None


@dataclass(frozen=True)
class CommandResult:
    command_name: str
    stream_ids: tuple[str, ...]
    appended_event_count: int
    loan_stream_version: int
    session_stream_version: int | None = None


@dataclass(frozen=True)
class GovernanceCommandResult:
    command_name: str
    stream_ids: tuple[str, ...]
    appended_event_count: int
    stream_versions: dict[str, int]
