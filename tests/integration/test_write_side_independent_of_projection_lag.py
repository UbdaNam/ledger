from __future__ import annotations

from uuid import uuid4

import pytest

from src.commands.handlers import handle_submit_application
from src.commands.models import SubmitApplicationCommand
from src.projections.daemon import ProjectionDaemon
from tests.fixtures.postgres import create_connected_event_store
from tests.fixtures.projections import clear_projection_state, seed_projection_history


@pytest.mark.asyncio
async def test_write_side_correctness_is_independent_of_projection_freshness() -> None:
    event_store = await create_connected_event_store()
    try:
        await clear_projection_state(event_store)
        await seed_projection_history(event_store)

        daemon = ProjectionDaemon(event_store, batch_size=100)
        await daemon.run_until_caught_up()

        new_application_id = f"app-lag-{uuid4()}"
        result = await handle_submit_application(
            SubmitApplicationCommand(
                application_id=new_application_id,
                applicant_id="lag-check",
                requested_amount=1337.0,
            ),
            event_store,
        )

        persisted = await event_store.load_stream(f"loan:{new_application_id}")
        lag_snapshot = await daemon.compute_lag("projection:application_summary")

        assert result.appended_event_count == 1
        assert len(persisted) == 1
        assert persisted[0].event_type == "loan.application_submitted"
        assert lag_snapshot.lag > 0
    finally:
        await event_store.close()
