from __future__ import annotations

from src.dashboard.state import DashboardUIState, default_state, mark_refreshed, read_state, write_state


def test_read_state_uses_defaults_for_missing_values() -> None:
    state = read_state({})

    assert state == default_state()


def test_write_state_round_trips_dashboard_fields() -> None:
    store: dict[str, object] = {}
    expected = DashboardUIState(
        selected_application_id="app-123",
        selected_session_id="session-123",
        auto_refresh_enabled=True,
        refresh_interval_seconds=10,
        last_refresh_at="2026-03-25T00:00:00+00:00",
        last_seen_global_position=42,
    )

    write_state(store, expected)
    actual = read_state(store)

    assert actual == expected


def test_mark_refreshed_updates_timestamp_and_position() -> None:
    baseline = DashboardUIState(
        selected_application_id="app-123",
        selected_session_id="session-123",
        auto_refresh_enabled=False,
        refresh_interval_seconds=5,
        last_refresh_at=None,
        last_seen_global_position=10,
    )

    updated = mark_refreshed(baseline, last_seen_global_position=25)

    assert updated.last_refresh_at is not None
    assert updated.last_seen_global_position == 25
    assert updated.selected_application_id == baseline.selected_application_id
    assert updated.selected_session_id == baseline.selected_session_id
