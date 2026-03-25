from __future__ import annotations

from typing import Any


def action_summary(result: dict[str, Any]) -> str:
    if result.get("ok") is True:
        tool_name = str(result.get("tool_name", "action"))
        count = int(result.get("appended_event_count", 0))
        return f"{tool_name} succeeded (appended_event_count={count})"

    error_type = str(result.get("error_type", "unknown_error"))
    message = str(result.get("message", "Unknown error"))
    return f"{error_type}: {message}"


def to_event_row(event: Any) -> dict[str, Any]:
    return {
        "global_position": event.global_position,
        "stream_id": event.stream_id,
        "stream_position": event.stream_position,
        "event_type": event.event_type,
        "recorded_at": event.recorded_at.isoformat(),
    }


def recency_label(as_of_global_position: int | None) -> str:
    if as_of_global_position is None:
        return "as_of_global_position: n/a"
    return f"as_of_global_position: {as_of_global_position}"


def render_error(st: Any, result: dict[str, Any]) -> None:
    suggested_action = result.get("suggested_action")
    base = action_summary(result)
    if suggested_action:
        st.error(f"{base}\nSuggested action: {suggested_action}")
    else:
        st.error(base)


def render_json(st: Any, payload: dict[str, Any], *, expanded: bool = False) -> None:
    st.json(payload, expanded=expanded)


def runtime_execution_summary(result: dict[str, Any]) -> str:
    runtime_path = str(result.get("runtime_path", "unknown_runtime"))
    status = str(result.get("status", "unknown_status"))
    application_id = str(result.get("application_id", "n/a"))
    session_id = str(result.get("session_id", "n/a"))
    return (
        f"runtime={runtime_path} status={status} "
        f"application_id={application_id} session_id={session_id}"
    )
