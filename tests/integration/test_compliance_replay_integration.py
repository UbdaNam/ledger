from __future__ import annotations

from uuid import uuid4

import pytest

from src.aggregates.compliance_record import ComplianceRecord
from src.commands.handlers import (
    handle_initialize_compliance_record,
    handle_record_compliance_check,
)
from src.commands.models import InitializeComplianceRecordCommand, RecordComplianceCheckCommand
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_compliance_replay_from_persisted_events_matches_expected_state() -> None:
    event_store = await create_connected_event_store()
    try:
        application_id = f"app-{uuid4()}"

        await handle_initialize_compliance_record(
            InitializeComplianceRecordCommand(application_id=application_id),
            event_store,
        )
        await handle_record_compliance_check(
            RecordComplianceCheckCommand(
                application_id=application_id,
                check_name="kyc",
                outcome="pass",
            ),
            event_store,
        )
        await handle_record_compliance_check(
            RecordComplianceCheckCommand(
                application_id=application_id,
                check_name="sanctions",
                outcome="waived",
            ),
            event_store,
        )

        persisted_events = await event_store.load_stream(f"compliance:{application_id}")
        replayed = ComplianceRecord.replay(application_id, persisted_events)

        assert replayed.initialized is True
        assert replayed.lifecycle_phase == "checks_recorded"
        assert replayed.required_checks == {"kyc": "pass", "sanctions": "waived"}
        assert replayed.last_event_version == 3
    finally:
        await event_store.close()
