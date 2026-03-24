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
class CommandResult:
    command_name: str
    stream_ids: tuple[str, ...]
    appended_event_count: int
    loan_stream_version: int
    session_stream_version: int | None = None
