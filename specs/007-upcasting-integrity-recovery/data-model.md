# Data Model — Upcasting, Integrity & Gas Town Recovery

## Entity: UpcastRule

### Identity

- `event_type: str`
- `from_version: int`

### Fields

- `to_version: int`
- `transform_name: str`
- `deterministic: bool`
- `inference_policy: str` (expected: `deterministic_only`)

### Validation Rules

- `from_version >= 1`
- `to_version = from_version + 1` for stepwise chain safety
- Transform must be total for registered source version

### Relationships

- One-to-many per event type across versions.

---

## Entity: UpcastedEventView

### Identity

- `event_id: UUID`

### Fields

- `event_type: str`
- `source_version: int`
- `effective_version: int`
- `payload: dict`
- `metadata: dict`
- `inference_notes: list[str]`

### Validation Rules

- `effective_version >= source_version`
- Upcasting must not mutate persisted source row.

### Relationships

- Derived from persisted `StoredEvent` at read time.

---

## Entity: IntegrityChainLink

### Identity

- `global_position: int`

### Fields

- `event_fingerprint: str` (hex SHA-256)
- `previous_link_hash: str` (hex SHA-256)
- `link_hash: str` (hex SHA-256)

### Validation Rules

- `global_position >= 1`
- Hash strings are fixed 64-char lowercase hex.
- `link_hash = SHA256(previous_link_hash + event_fingerprint)`

### Relationships

- Chain link N depends on chain link N-1.

---

## Entity: IntegrityVerificationResult

### Identity

- `verification_id: UUID | str` (runtime artifact)

### Fields

- `is_valid: bool`
- `evaluated_count: int`
- `first_failing_global_position: int | None`
- `expected_hash: str | None`
- `actual_hash: str | None`

### Validation Rules

- If `is_valid = True`, failure fields must be null.
- If `is_valid = False`, failing position and hash values must be present.

---

## Entity: ReconstructedAgentContext

### Identity

- `session_id: str`

### Fields

- `status: str` (`READY_TO_CONTINUE` | `NEEDS_RECONCILIATION`)
- `last_completed_action: str | None`
- `pending_work_reason: str | None`
- `history_summary: dict`
- `critical_recent_events: list[dict]`
- `event_count: int`

### Validation Rules

- `event_count >= 0`
- `critical_recent_events` preserve original event payload/metadata fields verbatim.
- `status = NEEDS_RECONCILIATION` when replay ends in unresolved lifecycle state.

### Relationships

- Derived from persisted `agent-session:{session_id}` stream events.

---

## Cross-Entity Rules

- Upcasting operates at load-time and does not write back to persisted event rows.
- Integrity chain uses persisted canonical values, not transformed upcast values, for tamper evidence.
- Gas Town recovery consumes upcasted event views for compatibility but traces to persisted event IDs/positions.
- Projection tables are not sources for integrity or recovery decisions.

---

## Implemented Transition Matrix (v1 -> v2)

- `agent.session_context_loaded`:
  - add `model_version` when absent
  - set `model_version = null` when deterministic inference is unavailable
  - append inference note when fallback is used

- `agent.credit_analysis_completed`:
  - add `model_version` when absent
  - set `model_version = null` when deterministic inference is unavailable
  - append inference note when fallback is used

- `loan.credit_analysis_completed`:
  - add compatibility field(s) required by v2 schema
  - deterministic-only derivation policy; otherwise null fallback with notes
