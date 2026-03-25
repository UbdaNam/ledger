from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from uuid import uuid4

import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.dashboard.components import action_summary, recency_label, render_error, render_json, runtime_execution_summary, to_event_row
from src.dashboard.data_access import DashboardDataAccess
from src.dashboard.state import DashboardUIState, mark_refreshed, read_state, write_state


@st.cache_resource
def _get_data_access() -> DashboardDataAccess:
    dsn = _resolve_database_url()
    return DashboardDataAccess(dsn=dsn)


def main() -> None:
    st.set_page_config(page_title="Ledger Streamlit Playground", layout="wide")
    st.title("Ledger Streamlit Playground Dashboard")
    st.caption("Presentation layer only — all actions/reads use real persisted backend behavior.")

    _render_environment_notice()

    data_access = _get_data_access()
    state = read_state(st.session_state)

    _render_sidebar(state)
    state = read_state(st.session_state)

    controls_col, feed_col = st.columns([1, 1])
    with controls_col:
        _render_controls_panel(data_access, state)
    with feed_col:
        _render_event_feed_panel(data_access, state)

    view_col1, view_col2 = st.columns([1, 1])
    with view_col1:
        _render_application_and_compliance_panel(data_access, state)
    with view_col2:
        _render_agent_and_recovery_panel(data_access, state)

    _render_health_panel(data_access, state)


def _render_environment_notice() -> None:
    if _resolve_database_url() is None:
        st.warning(
            "DATABASE_URL not found in environment or .env. Configure DATABASE_URL for real backend connectivity."
        )


def _resolve_database_url() -> str | None:
    env_database_url = os.getenv("DATABASE_URL")
    if env_database_url and env_database_url.strip():
        return env_database_url.strip()

    env_file = _REPO_ROOT / ".env"
    if not env_file.exists():
        return None

    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == "DATABASE_URL":
            normalized = value.strip().strip('"').strip("'")
            if normalized:
                return normalized

    return None


def _render_sidebar(state: DashboardUIState) -> None:
    st.sidebar.header("Dashboard Controls")
    selected_application_id = st.sidebar.text_input(
        "Selected Application ID",
        value=state.selected_application_id or "",
        help="Used by status/compliance/audit panels and workflow actions.",
    ).strip() or None
    selected_session_id = st.sidebar.text_input(
        "Selected Session ID",
        value=state.selected_session_id or "",
        help="Used by agent/session and recovery panels.",
    ).strip() or None

    auto_refresh_enabled = st.sidebar.toggle("Enable auto-refresh", value=state.auto_refresh_enabled)
    refresh_interval_seconds = st.sidebar.selectbox(
        "Auto-refresh interval (seconds)",
        options=[2, 5, 10],
        index=[2, 5, 10].index(state.refresh_interval_seconds if state.refresh_interval_seconds in {2, 5, 10} else 5),
    )

    write_state(
        st.session_state,
        DashboardUIState(
            selected_application_id=selected_application_id,
            selected_session_id=selected_session_id,
            auto_refresh_enabled=auto_refresh_enabled,
            refresh_interval_seconds=refresh_interval_seconds,
            last_refresh_at=state.last_refresh_at,
            last_seen_global_position=state.last_seen_global_position,
        ),
    )


def _render_controls_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Control Panel")
    st.info("Sample inputs are seed inputs only. Workflow outcomes are produced by real backend execution.")

    requested_amount = st.number_input("Sample Requested Amount", min_value=1000.0, value=15000.0, step=500.0)

    if st.button("Initialize Sample Application", use_container_width=True):
        app_id = state.selected_application_id or f"demo-app-{uuid4()}"
        session_id = state.selected_session_id or f"demo-session-{uuid4()}"
        result = data_access.initialize_sample_application(
            application_id=app_id,
            session_id=session_id,
            requested_amount=requested_amount,
        )
        _handle_action_result(result)
        refreshed = mark_refreshed(read_state(st.session_state))
        write_state(
            st.session_state,
            DashboardUIState(
                selected_application_id=result.get("application_id"),
                selected_session_id=result.get("session_id"),
                auto_refresh_enabled=refreshed.auto_refresh_enabled,
                refresh_interval_seconds=refreshed.refresh_interval_seconds,
                last_refresh_at=refreshed.last_refresh_at,
                last_seen_global_position=refreshed.last_seen_global_position,
            ),
        )

    if st.button("Run Real Workflow Path", use_container_width=True):
        if not state.selected_application_id or not state.selected_session_id:
            st.error("Set both selected application and session IDs before running workflow.")
        else:
            result = data_access.run_workflow(
                application_id=state.selected_application_id,
                session_id=state.selected_session_id,
            )
            if result.get("ok"):
                st.success("Workflow execution finished via real agent graph runtime path.")
            else:
                st.warning("Workflow encountered at least one non-success step; inspect payload.")
            st.caption(runtime_execution_summary(result))
            render_json(st, result, expanded=False)
            write_state(st.session_state, mark_refreshed(read_state(st.session_state)))

    if st.button("Restart / Resume (if supported)", use_container_width=True):
        if not state.selected_application_id or not state.selected_session_id:
            st.error("Set both selected application and session IDs before restart/resume.")
        else:
            result = data_access.restart_or_resume(
                application_id=state.selected_application_id,
                session_id=state.selected_session_id,
            )
            status = result.get("status")
            if result.get("ok"):
                st.success("Resume executed through real graph runtime path.")
            elif status == "reconciliation_required":
                st.warning("Unsafe partial state detected. Reconciliation is required before continuation.")
            else:
                st.warning("Resume failed or halted; inspect runtime response for details.")
            st.caption(runtime_execution_summary(result))
            render_json(st, result, expanded=False)
            write_state(st.session_state, mark_refreshed(read_state(st.session_state)))


def _handle_action_result(result: dict) -> None:
    if result.get("ok"):
        st.success("Sample initialization succeeded via real backend commands.")
        render_json(st, result, expanded=False)
        return

    st.error("Sample initialization failed.")
    render_json(st, result, expanded=False)


def _render_event_feed_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Live / Near-Real-Time Event Feed")
    st.caption(f"{recency_label(state.last_seen_global_position)} | last_refresh_at: {state.last_refresh_at or 'n/a'}")

    limit = st.slider("Feed page size", min_value=10, max_value=200, value=50, step=10)
    stream_filter = st.text_input("Filter by stream ID contains", value="").strip()
    event_type_filter = st.text_input("Filter by event type contains", value="").strip()

    should_refresh = st.button("Refresh feed", key="refresh-feed", use_container_width=True)
    if state.auto_refresh_enabled:
        time.sleep(float(state.refresh_interval_seconds))
        should_refresh = True

    if not should_refresh:
        return

    feed = data_access.load_event_feed(
        after_global_position=0,
        limit=limit,
        stream_filter=stream_filter or None,
        event_type_filter=event_type_filter or None,
    )
    rows = [to_event_row(event) for event in feed["events"]]
    if rows:
        st.dataframe(rows, use_container_width=True)
    else:
        st.info("No events found yet.")

    updated_state = mark_refreshed(read_state(st.session_state), last_seen_global_position=int(feed["max_global_position_seen"]))
    write_state(st.session_state, updated_state)


def _render_application_and_compliance_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Application / Compliance / Audit")

    if not state.selected_application_id:
        st.info("Set Selected Application ID to load application/compliance/audit views.")
        return

    try:
        session_id = state.selected_session_id or state.selected_application_id
        views = data_access.read_dashboard_views(application_id=state.selected_application_id, session_id=session_id)
        st.markdown("**Application Status**")
        render_json(st, views["application"], expanded=False)

        st.markdown("**Compliance View**")
        render_json(st, views["compliance"], expanded=False)

        st.markdown("**Audit Trail View**")
        render_json(st, views["audit"], expanded=False)
    except Exception as exc:
        render_error(st, {"ok": False, "error_type": "infrastructure_error", "message": str(exc), "suggested_action": "Check backend connectivity and identifiers."})


def _render_agent_and_recovery_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Agent / Session")

    if not state.selected_application_id or not state.selected_session_id:
        st.info("Set Selected Application ID and Selected Session ID to load agent/session views.")
        return

    try:
        views = data_access.read_dashboard_views(
            application_id=state.selected_application_id,
            session_id=state.selected_session_id,
        )
        st.markdown("**Agent Performance View**")
        render_json(st, views["performance"], expanded=False)

        st.markdown("**Session Recovery View**")
        render_json(st, views["session"], expanded=False)
    except Exception as exc:
        render_error(st, {"ok": False, "error_type": "infrastructure_error", "message": str(exc), "suggested_action": "Check backend connectivity and selected IDs."})


def _render_health_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Health / Integrity / Recovery")

    try:
        health_view = data_access.read_ledger_health()
        render_json(st, health_view, expanded=False)
    except Exception as exc:
        payload = {
            "ok": False,
            "error_type": "infrastructure_error",
            "message": str(exc),
            "suggested_action": "Check database connectivity and retry refresh.",
        }
        render_error(st, payload)

    if st.button("Run Integrity Check", key="run-integrity", use_container_width=True):
        result = data_access.run_integrity_check()
        st.write(action_summary(result))
        if result.get("ok"):
            st.success("Integrity check executed using real backend history.")
            render_json(st, result, expanded=False)
        else:
            render_error(st, result)


if __name__ == "__main__":
    main()
