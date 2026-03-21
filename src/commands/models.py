from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SubmitApplicationCommand:
    application_id: str
    applicant_id: str
    requested_amount: float


@dataclass(frozen=True)
class CreditAnalysisCompletedCommand:
    application_id: str
    session_id: str
    decision: str
    score_band: str


@dataclass(frozen=True)
class CommandResult:
    command_name: str
    stream_ids: tuple[str, ...]
    appended_event_count: int
    loan_stream_version: int
    session_stream_version: int | None = None
