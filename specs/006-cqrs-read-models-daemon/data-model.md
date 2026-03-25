# Data Model — CQRS Read Models & Projection Daemon

## Entity: ProjectionCheckpoint

### Identity

- `projection_name: str` (PK)

### Fields

- `last_seen_global_position: int`
- `updated_at: datetime`

### Validation Rules

- `last_seen_global_position >= 0`
- Position progression must be monotonic for each `projection_name`.

### Relationships

- One checkpoint row per projection table/processor.

---

## Entity: ApplicationSummaryProjection

### Identity

- `application_id: str` (PK)

### Fields

- `submitted: bool`
- `credit_analysis_completed: bool`
- `last_credit_decision: str | None`
- `compliance_status: str | None`
- `compliance_ready: bool`
- `last_correlation_id: str | None`
- `last_causation_id: str | None`
- `last_event_global_position: int`
- `updated_at: datetime`

### Source Events

- loan events (`loan.application_submitted`, `loan.credit_analysis_completed`)
- compliance events (`compliance.record_initialized`, `compliance.check_recorded`, `compliance.readiness_marked`)

### State Rules

- New rows are created when first relevant event appears.
- Latest valid event updates current-state fields.

---

## Entity: AgentPerformanceProjection

### Identity

- `session_id: str` (PK)

### Fields

- `context_loaded: bool`
- `credit_analysis_completed: bool`
- `model_version: str | None`
- `completion_count: int`
- `last_decision: str | None`
- `last_correlation_id: str | None`
- `last_causation_id: str | None`
- `last_event_global_position: int`
- `updated_at: datetime`

### Source Events

- session events (`agent.session_context_loaded`, `agent.credit_analysis_completed`)

### State Rules

- `completion_count` increments only on completion events.
- Current model/version details reflect latest applicable event.

---

## Entity: ComplianceAuditProjection

### Identity

- `view_id: str` (PK or deterministic key)

### Fields

- `application_id: str | None`
- `audit_ledger_id: str | None`
- `compliance_status: str | None`
- `readiness_reason: str | None`
- `audit_entry_count: int`
- `latest_linked_stream_id: str | None`
- `latest_linked_event_reference: str | None`
- `last_correlation_id: str | None`
- `last_causation_id: str | None`
- `last_event_global_position: int`
- `updated_at: datetime`

### Source Events

- compliance events
- audit events (`audit.ledger_initialized`, `audit.entry_recorded`, `audit.link_chain_extended`)

### State Rules

- Projection maintains latest governance-relevant compliance/audit status.
- Linkage fields track most recent causal references for review workflows.

---

## Cross-Entity Rules

- All projection rows are derived from persisted event stream only.
- Checkpoint progression happens after successful projection application.
- Rebuild from history must produce equivalent final projection state.
- Read-model staleness is allowed and treated as CQRS lag concern.
