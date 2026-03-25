from __future__ import annotations

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


def test_all_tools_publish_precondition_metadata_for_llm_consumption() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    definitions = server.list_tools()
    assert definitions

    for definition in definitions:
        assert definition.preconditions
        for precondition in definition.preconditions:
            assert isinstance(precondition.get("id"), str)
            assert isinstance(precondition.get("description"), str)
            assert isinstance(precondition.get("suggested_next_tools"), list)
