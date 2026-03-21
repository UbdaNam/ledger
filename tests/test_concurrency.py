from __future__ import annotations

import asyncio

import pytest

from src.models.domain_event_types import LOAN_CREDIT_ANALYSIS_COMPLETED
from src.models.events import OptimisticConcurrencyError
from tests.fixtures.domain_events import build_base_event, build_loan_submission_seed_event
from tests.fixtures.postgres import create_connected_event_store, unique_stream_id


@pytest.mark.asyncio
async def test_real_postgres_concurrency_same_expected_version_one_wins_one_fails() -> None:
    event_store = await create_connected_event_store()
    try:
        # setup seeding
        stream_id = unique_stream_id()
        application_id = stream_id.removeprefix("loan:")
        seed_event = build_loan_submission_seed_event(application_id=application_id)
        await event_store.append(
            stream_id=stream_id,
            events=[seed_event],
            expected_version=0,
            stream_metadata={"application_id": application_id},
        )

        baseline_version = await event_store.stream_version(stream_id)
        assert baseline_version == 1

        first_race_event = build_base_event(
            event_type=LOAN_CREDIT_ANALYSIS_COMPLETED,
            payload={"application_id": application_id, "decision": "approved", "actor": "race-1"},
        )
        second_race_event = build_base_event(
            event_type=LOAN_CREDIT_ANALYSIS_COMPLETED,
            payload={"application_id": application_id, "decision": "approved", "actor": "race-2"},
        )

        # concurrent execution via asyncio.gather
        race_results = await asyncio.gather(
            event_store.append(
                stream_id=stream_id,
                events=[first_race_event],
                expected_version=baseline_version,
                stream_metadata={"application_id": application_id},
            ),
            event_store.append(
                stream_id=stream_id,
                events=[second_race_event],
                expected_version=baseline_version,
                stream_metadata={"application_id": application_id},
            ),
            return_exceptions=True,
        )

        # assertion phase
        successes = [result for result in race_results if isinstance(result, list)]
        failures = [result for result in race_results if isinstance(result, Exception)]

        assert len(successes) == 1
        assert len(failures) == 1
        assert isinstance(failures[0], OptimisticConcurrencyError)

        persisted_events = await event_store.load_stream(stream_id)
        final_version = await event_store.stream_version(stream_id)

        assert len(persisted_events) == 2
        assert final_version == 2
        assert [event.stream_position for event in persisted_events] == [1, 2]
        assert persisted_events[0].event_type != LOAN_CREDIT_ANALYSIS_COMPLETED
        assert persisted_events[1].event_type == LOAN_CREDIT_ANALYSIS_COMPLETED
        assert persisted_events[1].payload["actor"] in {"race-1", "race-2"}
    finally:
        await event_store.close()
