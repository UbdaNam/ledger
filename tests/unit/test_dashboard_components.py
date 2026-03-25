from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

from src.dashboard.components import action_summary, recency_label, to_event_row


def test_action_summary_for_success_uses_event_count() -> None:
    result = {"ok": True, "tool_name": "submit_application", "appended_event_count": 2}

    summary = action_summary(result)

    assert "submit_application" in summary
    assert "appended_event_count=2" in summary


def test_action_summary_for_error_uses_typed_fields() -> None:
    result = {"ok": False, "error_type": "precondition_failed", "message": "already submitted"}

    summary = action_summary(result)

    assert summary == "precondition_failed: already submitted"


def test_recency_label_handles_none_and_values() -> None:
    assert recency_label(None) == "as_of_global_position: n/a"
    assert recency_label(11) == "as_of_global_position: 11"


def test_to_event_row_extracts_expected_columns() -> None:
    recorded_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    event = SimpleNamespace(
        global_position=7,
        stream_id="loan:app-1",
        stream_position=2,
        event_type="application_submitted",
        recorded_at=recorded_at,
    )

    row = to_event_row(event)

    assert row == {
        "global_position": 7,
        "stream_id": "loan:app-1",
        "stream_position": 2,
        "event_type": "application_submitted",
        "recorded_at": recorded_at.isoformat(),
    }
