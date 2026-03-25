from __future__ import annotations

from src.integrity.audit_chain import build_integrity_chain, verify_integrity_chain
from tests.fixtures.domain_events import build_stored_event


def test_integrity_chain_is_deterministic() -> None:
    events = [
        build_stored_event(stream_id="s-1", stream_position=1, event_type="e.a", payload={"x": 1}).model_copy(
            update={"global_position": 1}
        ),
        build_stored_event(stream_id="s-1", stream_position=2, event_type="e.b", payload={"y": 2}).model_copy(
            update={"global_position": 2}
        ),
    ]

    first = build_integrity_chain(events)
    second = build_integrity_chain(events)

    assert first == second


def test_integrity_chain_detects_mismatch_with_failing_position() -> None:
    events = [
        build_stored_event(stream_id="s-2", stream_position=1, event_type="e.a", payload={"x": 1}).model_copy(
            update={"global_position": 1}
        ),
        build_stored_event(stream_id="s-2", stream_position=2, event_type="e.b", payload={"y": 2}).model_copy(
            update={"global_position": 2}
        ),
    ]

    expected_chain = build_integrity_chain(events)
    tampered_events = [events[0], events[1].model_copy(update={"payload": {"y": 999}})]

    result = verify_integrity_chain(tampered_events, expected_chain)

    assert result.is_valid is False
    assert result.first_failing_global_position == 2
    assert result.expected_hash is not None
    assert result.actual_hash is not None
