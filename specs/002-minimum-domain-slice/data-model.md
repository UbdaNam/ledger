# Data Model: Minimum Domain Slice

## Overview

Feature 2 introduces domain state models reconstructed from persisted events,
without creating new authoritative persistence tables.

## Domain Entities

### 1) LoanApplication Aggregate State

- **Purpose**: Enforce minimum loan lifecycle rules from replayed event history.
- **State fields**:
  - `application_id`
  - `submitted` (bool)
  - `credit_analysis_completed` (bool)
  - `last_credit_result` (optional status summary)
- **Replayed events**:
  - `loan.application_submitted`
  - `loan.credit_analysis_completed`
- **Rules**:
  - Submission accepted only from valid initial lifecycle state.
  - Credit analysis completion accepted only after submission.

### 2) AgentSession Aggregate State

- **Purpose**: Enforce context-first rule for agent-driven analysis transitions.
- **State fields**:
  - `session_id`
  - `context_loaded` (bool)
  - `credit_analysis_completed` (bool)
- **Replayed events**:
  - `agent.session_context_loaded`
  - `agent.credit_analysis_completed`
- **Rules**:
  - Credit analysis completion requires prior context-loaded state.
  - Duplicate incompatible completion transitions are rejected.

### 3) Domain Commands (Handler Inputs)

- `SubmitApplicationCommand` (minimum required data for submission)
- `CreditAnalysisCompletedCommand` (minimum required data linking loan and session context)

### 4) Domain Events (Handler Outputs)

- Immutable events emitted by validated aggregate transitions and appended to EventStore.

## Relationships

- Loan command flow reads and writes loan stream events.
- Credit-analysis completion reads both loan and agent session streams before writing completion events.
- Aggregate truth is always derived from `events` table history via EventStore.

## Invariants

- No aggregate state is persisted as authoritative mutable rows.
- Replay order is stream position order from EventStore.
- Command success implies persisted event append; rejection implies no invalid append.
