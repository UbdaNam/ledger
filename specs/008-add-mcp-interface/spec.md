# Feature Specification: MCP Server & Tool/Resource Interface

**Feature Branch**: `[008-add-mcp-interface]`  
**Created**: 2026-03-25  
**Status**: Draft  
**Input**: User description: "MCP Server & Tool/Resource Interface"

## User Scenarios & Testing _(mandatory)_

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - Drive Full Loan Lifecycle via MCP Tools (Priority: P1)

As an enterprise platform operator, I need the full command workflow to be executable through MCP tools so external AI clients can run real lifecycle operations without internal shortcuts.

**Why this priority**: Without command-side MCP tools, the system cannot be exposed as enterprise infrastructure for agent-driven operations.

**Independent Test**: Execute the full lifecycle using MCP tool calls only (no direct internal function invocation), then verify persisted event history reflects each lifecycle step.

**Acceptance Scenarios**:

1. **Given** a valid new application request, **When** `submit_application` is called, **Then** the command is processed through real domain logic and persisted as real events.
2. **Given** a submitted application with required prior steps complete, **When** MCP tools for analysis, screening, compliance, decision, and review are called in valid order, **Then** each step returns structured success output and appends corresponding real events.

---

### User Story 2 - Query Ledger State via MCP Resources (Priority: P2)

As a read-side consumer, I need stable MCP resources for application, compliance, audit, session, and ledger-health views so dashboards and assistants can query current state at scale.

**Why this priority**: Command execution is insufficient without consistent read interfaces for monitoring and user-facing surfaces.

**Independent Test**: Read each required MCP resource after lifecycle events are persisted and verify responses match persisted truth and projection behavior rules.

**Acceptance Scenarios**:

1. **Given** persisted lifecycle events and projection updates, **When** required resources are queried, **Then** resources return state aligned to actual persisted data with projection-first behavior.

---

### User Story 3 - Safe Tooling for LLM Operations (Priority: P3)

As an AI integration owner, I need clear precondition documentation and typed structured errors so LLM-driven clients can safely recover from invalid action attempts.

**Why this priority**: Strong operational safety and deterministic client behavior depend on machine-usable preconditions and error contracts.

**Independent Test**: Invoke tools under invalid preconditions and confirm responses are typed structured errors, while valid calls continue returning typed structured success payloads.

**Acceptance Scenarios**:

1. **Given** missing or invalid lifecycle preconditions, **When** a tool is called, **Then** the response returns structured typed error data instead of unstructured text.
2. **Given** tool metadata is inspected by a client, **When** preconditions are read, **Then** guidance is explicit enough to choose the next valid tool call.

---

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- Tool call is made out of order (for example, decision generation before required checks complete).
- Tool call targets a non-existent application, session, or agent identifier.
- Resource request is made before projections have processed newly appended events.
- Resource request is made for a direct-stream exception path (audit trail, session replay context) where projection-first is intentionally bypassed.
- Integrity check is called when there is no event history yet.
- Multiple lifecycle operations share causal chains; trace metadata must remain intact.
- Duplicate or conflicting review actions are attempted for the same lifecycle stage.
- Invalid input payload shape is sent by an MCP client.

## Requirements _(mandatory)_

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST expose MCP tools for: `submit_application`, `record_credit_analysis`, `record_fraud_screening`, `record_compliance_check`, `generate_decision`, `record_human_review`, `start_agent_session`, and `run_integrity_check`.
- **FR-002**: Each MCP tool MUST invoke real command/domain logic and persist real events through the authoritative event store.
- **FR-003**: MCP tools MUST NOT bypass command handlers or aggregate validation rules.
- **FR-004**: MCP tools MUST return structured success payloads with stable machine-readable fields.
- **FR-005**: MCP tools MUST return typed structured error payloads for invalid requests, invalid preconditions, and domain rejections.
- **FR-006**: Tool descriptions MUST include explicit preconditions that are sufficient for LLM clients to determine valid next actions.
- **FR-007**: System MUST expose MCP resources for: `ledger://applications/{id}`, `ledger://applications/{id}/compliance`, `ledger://applications/{id}/audit-trail`, `ledger://agents/{id}/performance`, `ledger://agents/{id}/sessions/{session_id}`, and `ledger://ledger/health`.
- **FR-008**: Resources MUST be projection-first for scalable read paths where projections are the architectural read model.
- **FR-009**: Direct stream reads in resources MUST be limited to explicitly justified exceptions already defined by architecture (including audit trail and session replay contexts).
- **FR-010**: Resource responses MUST reflect actual persisted state and current projection/read exceptions policy.
- **FR-011**: MCP operations MUST preserve causal metadata and traceability across lifecycle actions.
- **FR-012**: Full loan lifecycle progression MUST be executable through MCP interface operations only, without direct Python function-call shortcuts in lifecycle tests.
- **FR-013**: Feature MUST include lifecycle testing that proves command-side and query-side behavior through MCP surfaces only.
- **FR-014**: Feature scope MUST exclude Streamlit UI, LangGraph wiring, and bonus what-if/regulatory packaging.
- **FR-015**: Feature MUST preserve event store primacy as system truth and MUST avoid fabricated MCP responses.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: Specify how this feature writes and reads from the event
  store as the only source of truth.
- **CA-002 Real Execution**: Specify how outputs are produced from real execution
  and persisted events; identify any sample input data and where it is allowed.
- **CA-003 Domain Enforcement**: List aggregate invariants and command-handler
  rules that enforce domain behavior.
- **CA-004 CQRS Boundaries**: Define write-side events and read-side projections;
  confirm projections are non-authoritative.
- **CA-005 Test Evidence**: Define required tests for replay, concurrency,
  projection integrity, upcasting, and recovery.
- **CA-006 Evolution Safety**: Define event versioning/upcasting approach with no
  historical rewrite.
- **CA-007 Delivery Scope**: Confirm required deliverables are completed before
  bonus work and repository structure constraints are preserved.

- **CA-001 Event Truth**: MCP tools append and load through the real event store path; no alternate command truth store is introduced.
- **CA-002 Real Execution**: Tool/resource outputs are derived from persisted command execution and read models, with no simulated lifecycle output.
- **CA-003 Domain Enforcement**: Domain validation remains in aggregates/handlers; MCP layer performs interface orchestration and typed payload shaping only.
- **CA-004 CQRS Boundaries**: Tools are command-side; resources are query-side; projection-first read policy is applied except justified direct-stream exceptions.
- **CA-005 Test Evidence**: Lifecycle test coverage demonstrates end-to-end tool execution and resource verification through MCP-only interactions.
- **CA-006 Evolution Safety**: Existing immutable event history and integrity/replay guarantees are preserved.
- **CA-007 Delivery Scope**: Deliverables are constrained to MCP interface modules, lifecycle tests, and narrowly scoped support updates only.

### Key Entities _(include if feature involves data)_

- **MCPToolDefinition**: Declares tool name, purpose, preconditions, required inputs, success schema, and typed error schema.
- **MCPToolInvocationResult**: Structured outcome for each tool call containing either command success data or typed failure data.
- **MCPResourceDocument**: Canonical read payload returned for each resource URI, aligned to projection-first query policy.
- **LifecycleTraceContext**: Correlation and causation metadata carried across MCP-triggered command operations.
- **MCPResourceExceptionPolicy**: Explicit rule set defining when direct stream reads are permitted instead of projection-backed reads.

### Assumptions

- Existing domain handlers already enforce lifecycle invariants for application, compliance, audit, and session flows.
- Projection read models from earlier features are available for projection-first resource responses.
- Audit trail and session replay remain architecturally justified direct-stream exceptions.

### Dependencies

- Depends on prior event store, domain command handlers, projection daemon/checkpoints, upcasting, integrity, and recovery capabilities.

## Success Criteria _(mandatory)_

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: 100% of required MCP tools are callable and produce structured success or typed structured error payloads.
- **SC-002**: 100% of required MCP resources resolve and return data aligned to persisted state and read-policy rules.
- **SC-003**: MCP-only lifecycle test completes full loan flow without direct internal function shortcuts.
- **SC-004**: 100% of invalid precondition tool calls return typed errors with actionable precondition guidance.
- **SC-005**: Resource behavior conforms to projection-first policy with direct-stream access observed only for explicitly justified exception resources.
- **SC-006**: Traceability metadata remains present and linkable across MCP-driven lifecycle operations.
