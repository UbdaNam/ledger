# Contract — Compliance Record & Audit Ledger

## Overview

This contract defines write-side command and event expectations for Feature 4. It is implementation-facing and constrained to aggregate/handler/event-store behavior.

## Command Contracts

### 1) InitializeComplianceRecord

Input fields:

- `application_id: UUID` (required)
- `metadata: dict | None` (optional, trace keys normalized)

Behavior:

- Emits `compliance.record_initialized` when stream is valid for initialization.
- Rejects duplicate initialization if aggregate already initialized.

### 2) RecordComplianceCheck

Input fields:

- `application_id: UUID` (required)
- `check_name: str` (required)
- `outcome: str` (required)
- `details: dict | None`
- `metadata: dict | None`

Behavior:

- Emits `compliance.check_recorded`.
- Validates outcome value and aggregate lifecycle permissions.

### 3) MarkComplianceReadiness

Input fields:

- `application_id: UUID` (required)
- `reason: str` (required)
- `metadata: dict | None`

Behavior:

- Emits `compliance.readiness_marked` only if required checks satisfy readiness rules.
- Rejects if checks are missing/incomplete/failing.

### 4) InitializeAuditLedger

Input fields:

- `audit_ledger_id: UUID` (required)
- `metadata: dict | None`

Behavior:

- Emits `audit.ledger_initialized`.
- Rejects duplicate initialization.

### 5) RecordAuditEntry

Input fields:

- `audit_ledger_id: UUID` (required)
- `action_type: str` (required)
- `actor_type: str` (required)
- `action_payload: dict` (required)
- `metadata: dict | None` (must include at least one trace anchor by rules)

Behavior:

- Emits `audit.entry_recorded`.
- Rejects orphan/context-free entries.

### 6) ExtendAuditLinkChain

Input fields:

- `audit_ledger_id: UUID` (required)
- `linked_stream_id: UUID | str` (required)
- `linked_event_reference: str` (required)
- `metadata: dict | None`

Behavior:

- Emits `audit.link_chain_extended` when causal extension is valid.
- Rejects broken-link attempts.

## Event Contracts

### Compliance event schemas

- `compliance.record_initialized`
  - payload: `{ "application_id": UUID }`
- `compliance.check_recorded`
  - payload: `{ "application_id": UUID, "check_name": str, "outcome": str, "details": object|null }`
- `compliance.readiness_marked`
  - payload: `{ "application_id": UUID, "reason": str }`

### Audit event schemas

- `audit.ledger_initialized`
  - payload: `{ "audit_ledger_id": UUID }`
- `audit.entry_recorded`
  - payload: `{ "audit_ledger_id": UUID, "action_type": str, "actor_type": str, "action_payload": object }`
- `audit.link_chain_extended`
  - payload: `{ "audit_ledger_id": UUID, "linked_stream_id": string, "linked_event_reference": string }`

## Metadata Contract

All emitted events SHOULD include normalized metadata keys:

- `correlation_id: str`
- `causation_id: str`

If absent on command input, handlers may derive defaults according to existing metadata normalization behavior.

## Error Contract

Handlers/aggregates raise domain exceptions for:

- invalid lifecycle transitions
- duplicate initialization
- invalid compliance outcome values
- readiness attempted before criteria satisfied
- orphan or broken audit link chain operations

## Replay Contract

Given ordered event history for a stream:

- replay MUST reconstruct identical aggregate state deterministically
- unknown events for that aggregate type MUST be ignored safely
- no direct state mutation outside `apply_*` transitions is allowed

## Explicitly Deferred (Out of Scope for Feature 4)

- projections/read-model implementation
- MCP integration
- Streamlit/dashboard work
- LangGraph/orchestration expansion
- event upcasting pipeline
- integrity subsystem implementation
