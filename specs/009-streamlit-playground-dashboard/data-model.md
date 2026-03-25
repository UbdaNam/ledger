# Data Model — Streamlit Playground Dashboard

## Entity: DashboardRunContext

### Identity

- `context_id: str` (UI session-scoped identifier)

### Fields

- `selected_application_id: str | None`
- `selected_session_id: str | None`
- `auto_refresh_enabled: bool`
- `refresh_interval_seconds: int`
- `last_refresh_at: str | None`
- `last_seen_global_position: int`

### Validation Rules

- Context state is non-authoritative and must never be treated as source of truth.
- `refresh_interval_seconds` must be from allowed UI options.
- `last_seen_global_position` advances only from persisted feed values.

---

## Entity: DashboardActionRequest

### Identity

- `action_id: str`

### Fields

- `action_type: str` (`initialize_sample` | `run_workflow` | `restart_or_resume` | `integrity_check` | `refresh`)
- `application_id: str | None`
- `session_id: str | None`
- `payload: dict`
- `requested_at: str`

### Validation Rules

- All action requests must map to supported backend operations.
- Write-side actions must route through command-side backend path (MCP tools).
- Unsupported restart/resume state must produce explicit non-fake rejection.

---

## Entity: DashboardActionResult

### Identity

- `action_id: str`

### Fields

- `ok: bool`
- `source: str` (expected: `mcp_tool` or `mcp_resource`)
- `result_payload: dict`
- `error_payload: dict | None`
- `observed_streams: list[str]`
- `observed_global_position: int | None`

### Validation Rules

- Result content must be backend-produced response data.
- `ok=false` responses must preserve typed error fields when provided by backend.

---

## Entity: EventFeedSnapshot

### Identity

- `snapshot_id: str`

### Fields

- `after_global_position: int`
- `events: list[EventFeedItem]`
- `max_global_position_seen: int`
- `refreshed_at: str`

### Validation Rules

- `events` must be sorted by `global_position` ascending.
- Feed entries are persisted facts only; no synthetic rows.

---

## Entity: EventFeedItem

### Identity

- `event_id: str`

### Fields

- `global_position: int`
- `stream_id: str`
- `stream_position: int`
- `event_type: str`
- `recorded_at: str`
- `payload_preview: dict`
- `metadata_preview: dict`

### Validation Rules

- `global_position` and stream identifiers must match persisted event history.
- Preview fields are derived from stored payload/metadata only.

---

## Entity: ApplicationStatusPanelModel

### Identity

- `application_id: str`

### Fields

- `submitted: bool`
- `credit_analysis_completed: bool`
- `last_credit_decision: str | None`
- `compliance_status: str | None`
- `compliance_ready: bool`
- `as_of_global_position: int | None`

### Validation Rules

- Derived from backend read path only.
- If projection lag exists, panel must show recency marker.

---

## Entity: ComplianceAuditPanelModel

### Identity

- `application_id: str`

### Fields

- `compliance_snapshot: dict`
- `audit_trail_events: list[dict]`
- `loaded_from: tuple[str, str]` (projection + stream_exception)

### Validation Rules

- Compliance summary comes from projection-backed resource.
- Audit trail comes from direct-stream exception resource.

---

## Entity: AgentSessionPanelModel

### Identity

- `session_id: str`

### Fields

- `agent_performance_rows: list[dict]`
- `session_recovery_data: dict`
- `session_health_status: str | None`
- `pending_work_items: list[str]`

### Validation Rules

- Agent performance must reflect projection-backed data.
- Recovery/session state must reflect persisted replay data.

---

## Entity: HealthIntegrityPanelModel

### Identity

- `panel_key: str` (`ledger_health`)

### Fields

- `max_global_position: int`
- `projection_lags: list[dict]`
- `integrity_check_result: dict | None`
- `recovery_indicator: dict | None`

### Validation Rules

- Health/lag values must come from backend resources.
- Integrity results must come from real `run_integrity_check` execution.

---

## Cross-Entity Rules

- Dashboard context can cache selected IDs and cursors, but authoritative values always come from backend responses.
- Control actions must update panels only via subsequent backend reads.
- Restart/resume controls may be enabled only when backend-derived state indicates support.
- Sample input generation must be visibly marked as demo input and must still pass through real command execution.
