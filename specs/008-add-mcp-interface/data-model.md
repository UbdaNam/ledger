# Data Model — MCP Server & Tool/Resource Interface

## Entity: MCPToolDefinition

### Identity

- `name: str`

### Fields

- `description: str`
- `preconditions: list[dict]`
- `request_schema: dict`
- `success_schema: dict`
- `error_schema: dict`

### Validation Rules

- `name` must be unique across MCP tools.
- `preconditions` must be non-empty for lifecycle-dependent tools.
- Request/success/error schema contracts must be explicit and machine-readable.

---

## Entity: MCPToolRequest

### Identity

- `request_id: str`

### Fields

- `tool_name: str`
- `arguments: dict`
- `trace_context: dict | None`

### Validation Rules

- `tool_name` must match registered tool definition.
- `arguments` must satisfy tool request schema before execution.

---

## Entity: MCPToolSuccess

### Identity

- `request_id: str`

### Fields

- `ok: bool` (always `true`)
- `tool_name: str`
- `result_type: str`
- `stream_ids: list[str]`
- `appended_event_count: int`
- `stream_versions: dict[str, int]`
- `trace_context: dict | None`

### Validation Rules

- `ok` must be true.
- `stream_ids` and `stream_versions` must align with persisted command effects.

---

## Entity: MCPToolError

### Identity

- `request_id: str`

### Fields

- `ok: bool` (always `false`)
- `tool_name: str`
- `error_type: str`
- `error_code: str`
- `message: str`
- `details: dict`
- `suggested_action: str | None`
- `retryable: bool`

### Validation Rules

- `error_type` must be one of: `validation_error`, `precondition_failed`, `domain_rejection`, `not_found`, `conflict`, `infrastructure_error`.
- `error_code` must be stable and tool/resource-specific.

---

## Entity: MCPResourceDocument

### Identity

- `uri: str`

### Fields

- `resource_type: str`
- `loaded_from: str` (`projection` | `stream_exception`)
- `data: dict`
- `as_of_global_position: int | None`

### Validation Rules

- `loaded_from=projection` for projection-backed resources.
- `loaded_from=stream_exception` only for approved exception resources.

---

## Entity: MCPResourceExceptionPolicy

### Identity

- `resource_uri_pattern: str`

### Fields

- `allow_direct_stream: bool`
- `justification: str`

### Validation Rules

- Direct-stream access must be explicitly justified and documented.

---

## Entity: MCPLifecycleTrace

### Identity

- `correlation_id: str`

### Fields

- `causation_chain: list[str]`
- `tool_call_sequence: list[str]`
- `affected_streams: list[str]`

### Validation Rules

- Trace identifiers must map to persisted event metadata.
- Sequence must be reproducible from persisted event chronology.

---

## Resource Mapping Model

- `ledger://applications/{id}` -> `application_summary_projection` (`loaded_from=projection`)
- `ledger://applications/{id}/compliance` -> `compliance_audit_projection` (`loaded_from=projection`)
- `ledger://applications/{id}/audit-trail` -> `events` stream history (`loaded_from=stream_exception`)
- `ledger://agents/{id}/performance` -> `agent_performance_projection` (`loaded_from=projection`)
- `ledger://agents/{id}/sessions/{session_id}` -> `agent-session:{session_id}` stream replay (`loaded_from=stream_exception`)
- `ledger://ledger/health` -> projection checkpoints + event max position (`loaded_from=projection`)

## Cross-Entity Rules

- MCP tools must route state changes through existing command handlers and event store appends.
- MCP resources must not mutate state.
- Projection-backed resources remain non-authoritative views of event truth.
- Direct-stream exception resources are read-only and history-focused.
