from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class DashboardUIState:
    selected_application_id: str | None
    selected_session_id: str | None
    auto_refresh_enabled: bool
    refresh_interval_seconds: int
    last_refresh_at: str | None
    last_seen_global_position: int


def default_state() -> DashboardUIState:
    return DashboardUIState(
        selected_application_id=None,
        selected_session_id=None,
        auto_refresh_enabled=False,
        refresh_interval_seconds=5,
        last_refresh_at=None,
        last_seen_global_position=0,
    )


def read_state(store: dict[str, Any]) -> DashboardUIState:
    base = default_state()
    return DashboardUIState(
        selected_application_id=_as_optional_str(store.get("selected_application_id"), base.selected_application_id),
        selected_session_id=_as_optional_str(store.get("selected_session_id"), base.selected_session_id),
        auto_refresh_enabled=bool(store.get("auto_refresh_enabled", base.auto_refresh_enabled)),
        refresh_interval_seconds=int(store.get("refresh_interval_seconds", base.refresh_interval_seconds)),
        last_refresh_at=_as_optional_str(store.get("last_refresh_at"), base.last_refresh_at),
        last_seen_global_position=int(store.get("last_seen_global_position", base.last_seen_global_position)),
    )


def write_state(store: dict[str, Any], state: DashboardUIState) -> None:
    store["selected_application_id"] = state.selected_application_id
    store["selected_session_id"] = state.selected_session_id
    store["auto_refresh_enabled"] = state.auto_refresh_enabled
    store["refresh_interval_seconds"] = state.refresh_interval_seconds
    store["last_refresh_at"] = state.last_refresh_at
    store["last_seen_global_position"] = state.last_seen_global_position


def mark_refreshed(state: DashboardUIState, *, last_seen_global_position: int | None = None) -> DashboardUIState:
    return DashboardUIState(
        selected_application_id=state.selected_application_id,
        selected_session_id=state.selected_session_id,
        auto_refresh_enabled=state.auto_refresh_enabled,
        refresh_interval_seconds=state.refresh_interval_seconds,
        last_refresh_at=datetime.now(timezone.utc).isoformat(),
        last_seen_global_position=(last_seen_global_position if last_seen_global_position is not None else state.last_seen_global_position),
    )


def _as_optional_str(value: Any, default: str | None) -> str | None:
    if value is None:
        return default
    if not isinstance(value, str):
        return default
    stripped = value.strip()
    return stripped or None
