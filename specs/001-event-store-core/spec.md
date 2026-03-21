# Feature Specification: Event Store Core

**Feature Branch**: `001-event-store-core`  
**Created**: 2026-03-17  
**Status**: Draft  
**Input**: User description: "Build the first feature of an Agentic Event Store & Enterprise Audit Infrastructure project as interim event-store foundation only."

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

### User Story 1 - Persist Immutable Events (Priority: P1)

As a platform engineer, I need an append-only event store backed by PostgreSQL so
the system records immutable facts as the sole source of truth.

**Why this priority**: Without durable, transactional event persistence, no later
aggregate, command, or audit behavior can be trustworthy.

**Independent Test**: Can be fully tested by applying the schema to a real
PostgreSQL database, appending events with expected versions, and verifying event
rows and outbox rows are written atomically.

**Acceptance Scenarios**:

1. **Given** an existing stream at version 3, **When** an append is submitted
   with `expected_version=3`, **Then** new events are persisted in stream order,
   stream version advances, and matching outbox rows are persisted in the same
   transaction.
2. **Given** an existing stream at version 3, **When** an append is submitted
   with `expected_version=2`, **Then** the append is rejected by optimistic
   concurrency and no event or outbox rows are committed.

---

### User Story 2 - Replay and Ordering Reads (Priority: P2)

As a platform engineer, I need stream and global event loading so downstream
domain logic can replay history deterministically.

**Why this priority**: Correct replay and deterministic ordering are required
before building aggregates and command handling in the next feature.

**Independent Test**: Can be fully tested by appending events to multiple
streams, calling stream and global load operations, and validating stream-local
and global order consistency.

**Acceptance Scenarios**:

1. **Given** multiple streams with interleaved appends, **When** `load_stream`
   and `load_all` are executed, **Then** stream-local order and global ordering
   are preserved and results are replayable.

---

### User Story 3 - Stream Metadata and Archival (Priority: P3)

As a compliance and operations stakeholder, I need stream metadata queries and
archival controls so I can manage lifecycle while retaining auditable history.

**Why this priority**: Metadata and archival support are required outcomes for
interim event store readiness and support enterprise audit operations.

**Independent Test**: Can be fully tested by creating streams, querying metadata,
archiving selected streams, and confirming archived streams are marked correctly
without historical fact mutation.

**Acceptance Scenarios**:

1. **Given** an active stream with persisted events, **When** metadata is
   requested through `get_stream_metadata`, **Then** current stream metadata is
   returned accurately.
2. **Given** an active stream, **When** `archive_stream` is executed, **Then**
   stream archival state is persisted and historical events remain immutable.

---

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- Append called with an empty event batch: request is rejected with no state
  change.
- Append called against a stream archived before the write: append is rejected
  and no event/outbox rows are committed.
- Concurrent writers to the same stream with the same `expected_version`: only
  one append succeeds.
- `load_stream` on a non-existent stream: returns an empty result without
  side effects.
- `load_all` with pagination boundaries around newly committed events: ordering
  remains stable and does not duplicate or skip committed events.
- `archive_stream` on an already archived stream: operation is idempotent.

## Requirements _(mandatory)_

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: The system MUST provide a PostgreSQL-backed append-only event store
  as the authoritative system of record.
- **FR-002**: The feature MUST deliver the required files:
  - `src/schema.sql`
  - `src/event_store.py`
  - `src/models/events.py`
- **FR-003**: The schema in `src/schema.sql` MUST include these tables:
  - `events`
  - `event_streams`
  - `projection_checkpoints`
  - `outbox`
- **FR-004**: The event store implementation in `src/event_store.py` MUST expose
  these operations:
  - `append`
  - `load_stream`
  - `load_all`
  - `stream_version`
  - `archive_stream`
  - `get_stream_metadata`
- **FR-005**: Event models in `src/models/events.py` MUST represent immutable
  event facts and their essential metadata.
- **FR-006**: `append` MUST be transactional and MUST enforce optimistic
  concurrency via `expected_version`.
- **FR-007**: `append` MUST persist outbox rows in the same transaction as
  appended events.
- **FR-008**: The store MUST preserve stream order and global ordering for all
  persisted events.
- **FR-009**: Streams MUST be replayable through read operations without
  requiring mutable state reconstruction tables as truth.
- **FR-010**: Stream metadata MUST be queryable via `get_stream_metadata`.
- **FR-011**: Streams MUST support archival via `archive_stream` without
  rewriting historical events.
- **FR-012**: The feature scope MUST be limited to event store core and MUST NOT
  include aggregates, command handlers, MCP, Streamlit, projections, LangGraph,
  upcasting, integrity subsystems, dashboard code, or a generic REST API.
- **FR-013**: Sample input data MAY be used only for local development and tests;
  the feature MUST NOT fabricate execution results or state transitions.

### Constitution Alignment _(mandatory)_

- **CA-001 Event Truth**: All state changes are represented by appended events in
  the event store; no alternate authoritative write path is introduced.
- **CA-002 Real Execution**: Event and outbox records come from real database
  transactions; only sample input data is allowed for local development/tests.
- **CA-003 Domain Enforcement**: This feature introduces no domain command layer;
  it enforces only store-level invariants (immutability, ordering, version
  checks) and defers business rules to the next feature.
- **CA-004 CQRS Boundaries**: This feature implements write-side event persistence
  and replay-oriented reads only; it does not introduce projections as truth.
- **CA-005 Test Evidence**: Acceptance tests validate transactional append,
  optimistic concurrency, replay ordering, outbox atomicity, metadata query, and
  archival behavior against a real PostgreSQL instance.
- **CA-006 Evolution Safety**: Historical events are immutable and never rewritten
  by this feature; archival updates stream metadata only.
- **CA-007 Delivery Scope**: Implementation remains interim event-store core only
  with required files and no excluded components.

### Key Entities _(include if feature involves data)_

- **Event**: Immutable persisted fact for a stream, including identifiers,
  stream position, global position, event type, payload, timestamps, and
  correlation/causation metadata.
- **Event Stream**: Logical sequence of events for a stream identifier,
  including stream version and archival status metadata.
- **Projection Checkpoint**: Read-side consumer checkpoint record used by later
  features to track last processed event position.
- **Outbox Message**: Durable dispatch record generated from appended events in
  the same transaction to guarantee reliable downstream publication.

### Assumptions

- A reachable PostgreSQL environment is available for local development and test
  validation.
- Authentication, authorization, and business-domain rules are intentionally out
  of scope for this interim feature.
- Consumers of `load_all` can provide paging boundaries appropriate for expected
  event volume.

## Success Criteria _(mandatory)_

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: The schema applies successfully to a real PostgreSQL database in
  one pass with all four required tables created.
- **SC-002**: In acceptance tests, 100% of successful appends produce matching
  event and outbox records within the same transaction.
- **SC-003**: In concurrency tests, conflicting appends with stale
  `expected_version` are rejected 100% of the time without partial writes.
- **SC-004**: Replay tests demonstrate deterministic ordering where 100% of
  loaded events preserve stream-local and global order as persisted.
- **SC-005**: Metadata and archival tests show 100% accuracy for stream version
  and archival state queries after updates.
- **SC-006**: Scope review confirms 0 unauthorized components added beyond
  interim event store core deliverables.
