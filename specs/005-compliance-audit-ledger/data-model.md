# Data Model — Compliance Record & Audit Ledger

## Entity: ComplianceRecord

### Identity

- `application_id: UUID` (stream identity)

### Core Fields

- `status: str` (e.g., `initialized`, `checks_recorded`, `ready`, `blocked`)
- `required_checks: dict[str, str]` (check name → outcome)
- `readiness_marked_at: datetime | None`
- `readiness_reason: str | None`
- `last_event_version: int`

### Relationships

- Related to `LoanApplication` by shared `application_id` context.
- May causally reference `AgentSession` decisions through metadata chain.

### Validation Rules

- Cannot mark readiness before required checks exist.
- Cannot regress from `ready` to earlier lifecycle state without explicit future event type (out of scope now).
- Check outcomes must be valid domain values (`pass`, `fail`, `waived` or equivalent explicit set).

### State Transitions

- `uninitialized` → `initialized` via `compliance.record_initialized`
- `initialized` → `checks_recorded` via `compliance.check_recorded`
- `checks_recorded` → `ready` via `compliance.readiness_marked` (guarded)
- `checks_recorded` → `blocked` when checks indicate failing/incomplete readiness criteria

---

## Entity: AuditLedger

### Identity

- `audit_ledger_id: UUID` (stream identity)

### Core Fields

- `entries: list[AuditEntry]`
- `entry_count: int`
- `last_correlation_id: str | None`
- `last_causation_id: str | None`
- `last_event_version: int`

### Nested Value: AuditEntry

- `entry_id: UUID`
- `action_type: str`
- `actor_type: str` (e.g., `system`, `agent`, `policy_engine`)
- `action_payload: dict`
- `recorded_at: datetime`
- `correlation_id: str | None`
- `causation_id: str | None`

### Relationships

- May reference `ComplianceRecord` stream and/or `LoanApplication` stream using trace metadata and optional payload references.
- Can be linked causally to `AgentSession`-originating actions.

### Validation Rules

- `audit.entry_recorded` requires at least one trace anchor (`correlation_id` or explicit reference field).
- `audit.link_chain_extended` must not introduce orphan links.
- Entry ordering must follow event version ordering.

### State Transitions

- `uninitialized` → `initialized` via `audit.ledger_initialized`
- `initialized` → `active` via first `audit.entry_recorded`
- `active` stays `active` via subsequent `audit.entry_recorded` / `audit.link_chain_extended`

---

## Cross-Entity Consistency Rules

- Compliance readiness events must emit trace metadata that can be followed in audit ledger history.
- Governance actions that touch both compliance and audit streams may use atomic multi-stream append to avoid split-brain writes.
- Replay of either aggregate from persisted events must reconstruct equivalent deterministic state.
