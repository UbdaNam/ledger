from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any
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
    _hydrate_env_from_dotenv()
    st.caption("Presentation layer only — all actions/reads use real persisted backend behavior.")

    _render_environment_notice()
    _render_llm_mode_notice()

    data_access = _get_data_access()
    state = read_state(st.session_state)
    _render_overview_banner(state)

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


def _render_llm_mode_notice() -> None:
    configured_provider = (_resolve_env_var("LEDGER_LLM_PROVIDER") or "").strip().lower()
    if configured_provider:
        provider = configured_provider
    else:
        provider = "openrouter" if (_resolve_env_var("OPENROUTER_API_KEY") or "").strip() else "disabled"
    if provider == "disabled":
        st.info("LLM provider is disabled; agent stage gating uses deterministic fallback decisions.")
        return
    st.caption(f"LLM provider: {provider}")


def _render_overview_banner(state: DashboardUIState) -> None:
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Application", state.selected_application_id or "Not selected")
    with col2:
        st.metric("Session", state.selected_session_id or "Not selected")
    with col3:
        st.metric("Last Seen Event", str(state.last_seen_global_position or 0))
    with col4:
        st.metric("Last Refresh", state.last_refresh_at or "Not yet")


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
    
def _resolve_env_var(name: str) -> str | None:
    value = os.getenv(name)
    if value and value.strip():
        return value.strip()

    env_file = _REPO_ROOT / ".env"
    if not env_file.exists():
        return None

    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_value = line.split("=", 1)
        if key.strip() != name:
            continue
        normalized = raw_value.strip().strip('"').strip("'")
        return normalized or None

    return None

def _hydrate_env_from_dotenv() -> None:
    env_file = _REPO_ROOT / ".env"
    if not env_file.exists():
        return

    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_value = line.split("=", 1)
        normalized_key = key.strip()
        normalized_value = raw_value.strip().strip('"').strip("'")
        if normalized_key and normalized_value:
            os.environ.setdefault(normalized_key, normalized_value)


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
    st.info("Use the buttons in order: 1) Initialize, 2) Run Workflow, 3) Review status panels below.")
    clear_before_run = st.checkbox(
        "Clear database tables before workflow run",
        value=bool(st.session_state.get("clear_before_workflow_run", False)),
        help="Use for demos/testing to guarantee a clean run each time.",
        key="clear-before-workflow-run",
    )
    st.session_state["clear_before_workflow_run"] = clear_before_run

    if st.button("Clear All Data Now", use_container_width=True):
        cleared = data_access.clear_demo_data()
        if cleared.get("ok"):
            st.success(str(cleared.get("message", "Database cleared.")))
            st.session_state.pop("last_workflow_result", None)
            write_state(
                st.session_state,
                DashboardUIState(
                    selected_application_id=None,
                    selected_session_id=None,
                    auto_refresh_enabled=state.auto_refresh_enabled,
                    refresh_interval_seconds=state.refresh_interval_seconds,
                    last_refresh_at=state.last_refresh_at,
                    last_seen_global_position=0,
                ),
            )
        else:
            st.error("Failed to clear database tables.")

    requested_amount = st.number_input("Sample Requested Amount", min_value=1000.0, value=15000.0, step=500.0)

    if st.button("Initialize Sample Application", use_container_width=True):
        app_id = state.selected_application_id or f"demo-app-{uuid4()}"
        session_id = state.selected_session_id or f"demo-session-{uuid4()}"
        result = data_access.initialize_sample_application(
            application_id=app_id,
            session_id=session_id,
            requested_amount=requested_amount,
        )
        _handle_action_result(data_access, result)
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
            if clear_before_run:
                cleared = data_access.clear_demo_data()
                if not cleared.get("ok"):
                    st.error("Unable to clear database tables before workflow run.")
                    return
                st.info("Database cleared before workflow run.")
                st.session_state.pop("last_workflow_result", None)

            result = data_access.run_workflow(
                application_id=state.selected_application_id,
                session_id=state.selected_session_id,
            )
            if result.get("ok"):
                st.success("Workflow execution finished via real agent graph runtime path.")
            else:
                st.warning("Workflow encountered at least one non-success step; inspect payload.")
            st.caption(runtime_execution_summary(result))
            _render_workflow_progress(result)
            _render_recent_workflow_events(
                data_access,
                application_id=state.selected_application_id,
                session_id=state.selected_session_id,
            )
            st.session_state["last_workflow_result"] = result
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
            _render_workflow_progress(result)
            _render_recent_workflow_events(
                data_access,
                application_id=state.selected_application_id,
                session_id=state.selected_session_id,
            )
            st.session_state["last_workflow_result"] = result
            write_state(st.session_state, mark_refreshed(read_state(st.session_state)))

    last_workflow = st.session_state.get("last_workflow_result")
    if isinstance(last_workflow, dict):
        st.markdown("**Latest Workflow Run**")
        _render_workflow_progress(last_workflow)


def _handle_action_result(data_access: DashboardDataAccess, result: dict) -> None:
    action_rows = []
    for action_name, payload in (result.get("results") or {}).items():
        action_rows.append(
            {
                "action": action_name,
                "ok": bool(payload.get("ok")),
                "error_type": payload.get("error_type"),
                "error_code": payload.get("error_code"),
                "appended_event_count": payload.get("appended_event_count"),
                "message": payload.get("message"),
            }
        )

    if result.get("ok"):
        st.success("Sample initialization succeeded via real backend commands.")
        if action_rows:
            st.dataframe(action_rows, use_container_width=True)
        app_id = str(result.get("application_id") or "").strip()
        session_id = str(result.get("session_id") or "").strip()
        stream_filter = app_id or session_id or None
        if stream_filter:
            feed = data_access.load_event_feed(limit=20, stream_filter=stream_filter)
            rows = [to_event_row(event) for event in feed.get("events", [])]
            if rows:
                st.markdown("**Recent Event Store Rows**")
                st.dataframe(rows, use_container_width=True)
        with st.expander("Show technical details", expanded=False):
            render_json(st, result, expanded=False)
        return

    st.error("Sample initialization failed.")
    if action_rows:
        st.dataframe(action_rows, use_container_width=True)
    with st.expander("Show technical details", expanded=False):
        render_json(st, result, expanded=False)


def _render_event_feed_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Live Event Store Activity")
    st.caption(f"{recency_label(state.last_seen_global_position)} | last_refresh_at: {state.last_refresh_at or 'n/a'}")

    limit = st.slider("Feed page size", min_value=10, max_value=200, value=50, step=10)
    stream_filter = st.text_input("Filter by stream ID contains", value="").strip()
    event_type_filter = st.text_input("Filter by event type contains", value="").strip()

    should_refresh = st.button("Refresh feed now", key="refresh-feed", use_container_width=True)
    if state.auto_refresh_enabled:
        should_refresh = True

    if not should_refresh:
        return

    full_feed = data_access.load_event_feed(
        after_global_position=0,
        limit=limit,
        stream_filter=stream_filter or None,
        event_type_filter=event_type_filter or None,
    )
    prior_position = max(int(state.last_seen_global_position), 0)
    rows = []
    new_count = 0
    for event in full_feed["events"]:
        row = to_event_row(event)
        is_new = int(event.global_position) > prior_position
        if is_new:
            new_count += 1
        row["is_new"] = is_new
        rows.append(row)

    if new_count:
        st.success(f"{new_count} new event(s) detected.")

    if rows:
        st.dataframe(rows, use_container_width=True)
    else:
        st.info("No events found yet.")

    updated_state = mark_refreshed(
        read_state(st.session_state),
        last_seen_global_position=int(full_feed["max_global_position_seen"]),
    )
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
        app_data = views["application"].get("data", {})
        app_table = [
            {"Item": "Application ID", "Value": app_data.get("application_id")},
            {"Item": "Submitted", "Value": app_data.get("submitted")},
            {"Item": "Credit Analysis Completed", "Value": app_data.get("credit_analysis_completed")},
            {"Item": "Compliance Status", "Value": app_data.get("compliance_status")},
            {"Item": "Decision", "Value": app_data.get("last_credit_decision")},
        ]
        st.table(app_table)

        st.markdown("**Compliance Status**")
        compliance_data = views["compliance"].get("data", {})
        compliance_table = [
            {"Item": "Status", "Value": compliance_data.get("compliance_status")},
            {"Item": "Readiness Reason", "Value": compliance_data.get("readiness_reason")},
            {"Item": "Audit Entries", "Value": compliance_data.get("audit_entry_count")},
        ]
        st.table(compliance_table)

        st.markdown("**Audit Timeline (latest first)**")
        audit_events = views["audit"].get("data", {}).get("events", [])
        if audit_events:
            audit_rows = [
                {
                    "global_position": event.get("global_position"),
                    "event_type": event.get("event_type"),
                    "stream_position": event.get("stream_position"),
                    "recorded_at": event.get("recorded_at"),
                }
                for event in list(reversed(audit_events))[:15]
            ]
            st.dataframe(audit_rows, use_container_width=True)
        else:
            st.info("No audit events yet.")

        human_review_rows = []
        for event in audit_events:
            payload = event.get("payload", {})
            if payload.get("action_type") != "human_review_recorded":
                continue
            action_payload = payload.get("action_payload", {})
            human_review_rows.append(
                {
                    "reviewer_id": action_payload.get("reviewer_id"),
                    "review_outcome": action_payload.get("review_outcome"),
                    "notes": action_payload.get("notes"),
                    "recorded_at": event.get("recorded_at"),
                }
            )

        st.markdown("**Human Review**")
        if human_review_rows:
            st.dataframe(list(reversed(human_review_rows))[:10], use_container_width=True)
        else:
            st.info("No human review recorded yet.")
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
        st.markdown("**Agent Performance**")
        performance_rows = views["performance"].get("data", {}).get("rows", [])
        if performance_rows:
            display_rows = [
                {
                    "session_id": row.get("session_id"),
                    "context_loaded": row.get("context_loaded"),
                    "credit_analysis_completed": row.get("credit_analysis_completed"),
                    "model_version": row.get("model_version"),
                    "last_decision": row.get("last_decision"),
                    "updated_at": row.get("updated_at"),
                }
                for row in performance_rows
            ]
            st.dataframe(display_rows, use_container_width=True)
        else:
            st.info("Agent performance view is not available yet.")

        st.markdown("**Recovery Status**")
        session_data = views["session"].get("data", {})
        recovery_table = [
            {"Item": "Session ID", "Value": session_data.get("session_id")},
            {"Item": "Status", "Value": session_data.get("status")},
            {"Item": "Health", "Value": session_data.get("session_health_status")},
            {"Item": "Last Completed Action", "Value": session_data.get("last_completed_action")},
            {"Item": "Pending Reason", "Value": session_data.get("pending_work_reason")},
        ]
        st.table(recovery_table)
    except Exception as exc:
        render_error(st, {"ok": False, "error_type": "infrastructure_error", "message": str(exc), "suggested_action": "Check backend connectivity and selected IDs."})


def _render_health_panel(data_access: DashboardDataAccess, state: DashboardUIState) -> None:
    st.subheader("Health / Integrity / Recovery")

    try:
        health_view = data_access.read_ledger_health()
        health_data = health_view.get("data", {})
        st.metric("Ledger Max Global Position", str(health_data.get("max_global_position", "n/a")))
        lag_rows = health_data.get("projection_lags", [])
        if lag_rows:
            st.dataframe(lag_rows, use_container_width=True)
        with st.expander("Show technical health payload", expanded=False):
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


def _render_workflow_progress(result: dict[str, Any]) -> None:
    execution = result.get("execution") if isinstance(result, dict) else None
    stage_results = execution.get("stage_results", []) if isinstance(execution, dict) else []
    if not stage_results:
        st.info("No workflow step history available yet.")
        return

    rows = []
    success_count = 0
    for item in stage_results:
        status = str(item.get("status", "unknown"))
        if status in {"succeeded", "skipped"}:
            success_count += 1
        rows.append(
            {
                "Step": item.get("stage_name"),
                "Action": item.get("mcp_operation_name"),
                "Status": status,
                "Reason": item.get("error_type") or item.get("error_code") or "",
            }
        )

    progress_value = min(success_count / max(len(stage_results), 1), 1.0)
    st.progress(progress_value, text=f"Workflow progress: {int(progress_value * 100)}%")
    st.dataframe(rows, use_container_width=True)


def _render_recent_workflow_events(
    data_access: DashboardDataAccess,
    *,
    application_id: str,
    session_id: str,
) -> None:
    app_feed = data_access.load_event_feed(limit=40, stream_filter=application_id)
    session_feed = data_access.load_event_feed(limit=40, stream_filter=session_id)
    combined_events = list(app_feed.get("events", [])) + list(session_feed.get("events", []))

    by_position: dict[int, Any] = {}
    for event in combined_events:
        by_position[int(event.global_position)] = event

    ordered = [by_position[pos] for pos in sorted(by_position.keys(), reverse=True)]
    if not ordered:
        return

    st.markdown("**Latest Workflow Events**")
    st.dataframe([to_event_row(event) for event in ordered[:20]], use_container_width=True)


if __name__ == "__main__":
    main()
