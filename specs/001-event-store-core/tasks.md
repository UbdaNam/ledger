# Tasks: Event Store Core

**Input**: Design documents from `/specs/001-event-store-core/`
**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/event-store-interface.md](./contracts/event-store-interface.md), [quickstart.md](./quickstart.md)

**Tests**: Include real PostgreSQL integration tests to prove append transactionality, concurrency, ordering, metadata, and archival behavior.

**Organization**: Tasks are grouped by user story so each story can be implemented and verified independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete task)
- **[Story]**: User story label (`[US1]`, `[US2]`, `[US3]`) for traceability
- Every task includes an exact file path

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Minimal Python + uv + PostgreSQL setup for real end-to-end execution.

- [ ] T001 Initialize Python project metadata and uv settings in pyproject.toml
- [ ] T002 Add runtime dependencies (`asyncpg`, `pydantic`) in pyproject.toml
- [ ] T003 Add test dependencies (`pytest`, `pytest-asyncio`) in pyproject.toml
- [ ] T004 Create source package layout placeholders in src/**init**.py and src/models/**init**.py
- [ ] T005 [P] Configure pytest discovery and asyncio mode in pytest.ini
- [ ] T006 [P] Add integration test database environment template in .env.example

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Foundation required before any story work.

- [ ] T007 Implement required PostgreSQL schema tables and constraints in src/schema.sql
- [ ] T008 Add schema indexes for stream ordering/global ordering lookups in src/schema.sql
- [ ] T009 Create SQL schema application verification test in tests/integration/test_schema_apply.py
- [ ] T010 Create shared test DB fixture and cleanup utilities in tests/fixtures/postgres.py
- [ ] T011 Add deterministic sample seed input utility for local dev/tests in tests/fixtures/sample_events.py

**Checkpoint**: Database foundation is runnable and validated against a real PostgreSQL instance.

---

## Phase 3: User Story 1 - Persist Immutable Events (Priority: P1) 🎯 MVP

**Goal**: Implement append-only persistence with optimistic concurrency and atomic outbox writes.

**Independent Test**: Apply schema, append events with `expected_version`, verify event and outbox rows commit atomically, and stale version appends fail without partial writes.

### Tests for User Story 1

- [ ] T012 [P] [US1] Create append success transaction test in tests/integration/test_append_success.py
- [ ] T013 [P] [US1] Create stale expected_version failure test in tests/integration/test_append_concurrency.py
- [ ] T014 [P] [US1] Create archived stream append rejection test in tests/integration/test_append_archived_stream.py
- [ ] T015 [P] [US1] Create outbox atomicity test in tests/integration/test_append_outbox_atomicity.py

### Implementation for User Story 1

- [ ] T016 [US1] Define `BaseEvent`, `StoredEvent`, `StreamMetadata`, `DomainError`, and `OptimisticConcurrencyError` in src/models/events.py
- [ ] T017 [US1] Implement EventStore initialization, DB pool wiring, and transaction scaffolding in src/event_store.py
- [ ] T018 [US1] Implement `append` expected_version validation and stream position assignment in src/event_store.py
- [ ] T019 [US1] Implement `append` event insertion, stream metadata update, and outbox insertion in src/event_store.py
- [ ] T020 [US1] Add deterministic JSON serialization helper logic for payload/metadata in src/event_store.py
- [ ] T021 [US1] Add acceptance verification notes for append transaction flow in specs/001-event-store-core/quickstart.md

**Checkpoint**: Immutable append transaction behavior is complete and proven on real PostgreSQL.

---

## Phase 4: User Story 2 - Replay and Ordering Reads (Priority: P2)

**Goal**: Implement deterministic stream and global read paths for replay.

**Independent Test**: Append interleaved events across streams and verify `load_stream` and `load_all` ordering guarantees.

### Tests for User Story 2

- [ ] T022 [P] [US2] Create `load_stream` ordering and range test in tests/integration/test_load_stream.py
- [ ] T023 [P] [US2] Create `load_all` global ordering and pagination test in tests/integration/test_load_all.py
- [ ] T024 [P] [US2] Create stream version lookup test in tests/integration/test_stream_version.py

### Implementation for User Story 2

- [ ] T025 [US2] Implement `load_stream` with deterministic stream_position ordering in src/event_store.py
- [ ] T026 [US2] Implement `load_all` with deterministic global_position ordering in src/event_store.py
- [ ] T027 [US2] Implement `stream_version` behavior for existing and unknown streams in src/event_store.py
- [ ] T028 [US2] Add acceptance verification notes for replay/read behavior in specs/001-event-store-core/quickstart.md

**Checkpoint**: Replay-oriented load behavior is complete and independently verifiable.

---

## Phase 5: User Story 3 - Stream Metadata and Archival (Priority: P3)

**Goal**: Implement stream metadata access and archival lifecycle support.

**Independent Test**: Query metadata, archive streams idempotently, and verify append rejection after archival while preserving historical facts.

### Tests for User Story 3

- [ ] T029 [P] [US3] Create stream metadata retrieval test in tests/integration/test_get_stream_metadata.py
- [ ] T030 [P] [US3] Create archive stream idempotency and state transition test in tests/integration/test_archive_stream.py
- [ ] T031 [P] [US3] Create post-archive append rejection regression test in tests/integration/test_archive_blocks_append.py

### Implementation for User Story 3

- [ ] T032 [US3] Implement `get_stream_metadata` mapping to `StreamMetadata` in src/event_store.py
- [ ] T033 [US3] Implement `archive_stream` idempotent archival update in src/event_store.py
- [ ] T034 [US3] Ensure archive metadata (`archived_at`, reason/by metadata) persistence in src/event_store.py
- [ ] T035 [US3] Add acceptance verification notes for metadata and archival behavior in specs/001-event-store-core/quickstart.md

**Checkpoint**: Metadata and archival capabilities are complete and independently verifiable.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final readiness checks, documentation alignment, and explicit deferred scope.

- [ ] T036 [P] Run full integration suite against real PostgreSQL and record results in specs/001-event-store-core/quickstart.md
- [ ] T037 [P] Document deferred feature boundaries (aggregates, command handlers, projections, MCP, Streamlit, LangGraph, upcasting, integrity, dashboard) in specs/001-event-store-core/plan.md
- [ ] T038 Validate constitution compliance evidence for source-of-truth, no-fake-execution, and submission fidelity in specs/001-event-store-core/plan.md
- [ ] T039 Verify required file structure exists exactly (`src/schema.sql`, `src/models/events.py`, `src/event_store.py`) in specs/001-event-store-core/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Starts immediately.
- **Phase 2 (Foundational)**: Depends on Phase 1.
- **Phase 3 (US1)**: Depends on Phase 2.
- **Phase 4 (US2)**: Depends on Phase 3 for usable append path and models.
- **Phase 5 (US3)**: Depends on Phase 3 and partially on Phase 4 read mappings.
- **Phase 6 (Polish)**: Depends on all prior phases.

### User Story Dependencies

- **US1 (P1)**: No story dependency; mandatory MVP.
- **US2 (P2)**: Depends on US1 append infrastructure.
- **US3 (P3)**: Depends on US1 metadata state and benefits from US2 read validation.

### Within Each User Story

- Write tests first where listed, confirm they fail.
- Implement models/operations.
- Re-run story tests and acceptance checks.
- Update quickstart acceptance notes.

---

## Parallel Execution Examples

### User Story 1

- Run in parallel: T012, T013, T014, T015
- Then sequential: T016 → T017 → T018 → T019 → T020 → T021

### User Story 2

- Run in parallel: T022, T023, T024
- Then sequential: T025 → T026 → T027 → T028

### User Story 3

- Run in parallel: T029, T030, T031
- Then sequential: T032 → T033 → T034 → T035

---

## Implementation Strategy

### MVP First (US1 only)

1. Complete Phase 1 and Phase 2.
2. Deliver Phase 3 (US1) with passing real-DB tests.
3. Validate append transactionality, concurrency checks, and outbox atomicity.

### Incremental Delivery

1. Add US2 for deterministic replay loads.
2. Add US3 for stream metadata and archival lifecycle.
3. Finish with Phase 6 compliance and scope guardrails.

### Deferred to Later Features (Explicit)

- Aggregates and command handlers
- Projection processors and checkpoint advancement workflows
- MCP interfaces
- Streamlit UI/dashboard
- LangGraph orchestration
- Event upcasting workflows
- Advanced integrity mechanisms (e.g., cryptographic chaining)
