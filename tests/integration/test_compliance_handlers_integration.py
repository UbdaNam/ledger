from __future__ import annotations

from uuid import uuid4

import pytest

from src.aggregates.compliance_record import ComplianceRecord
from src.commands.handlers import (
    handle_initialize_compliance_record,
    handle_mark_compliance_readiness,
    handle_record_compliance_check,
)
from src.commands.models import (
    InitializeComplianceRecordCommand,
    MarkComplianceReadinessCommand,
    RecordComplianceCheckCommand,
)
from tests.fixtures.postgres import create_connected_event_store


@pytest.mark.asyncio
async def test_compliance_handlers_persist_and_replay_from_real_store() -> None:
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
                details={"provider": "internal"},
            ),
            event_store,
        )
        await handle_mark_compliance_readiness(
            MarkComplianceReadinessCommand(
                application_id=application_id,
                reason="all checks satisfied",
            ),
            event_store,
        )

        stream_id = f"compliance:{application_id}"
        persisted_events = await event_store.load_stream(stream_id)
        replayed = ComplianceRecord.replay(application_id, persisted_events)

        assert len(persisted_events) == 3
        assert persisted_events[0].event_type == "compliance.record_initialized"
        assert persisted_events[1].event_type == "compliance.check_recorded"
        assert persisted_events[2].event_type == "compliance.readiness_marked"
        assert replayed.lifecycle_phase == "ready"
        assert replayed.required_checks["kyc"] == "pass"
        assert replayed.readiness_reason == "all checks satisfied"
    finally:
        await event_store.close()
