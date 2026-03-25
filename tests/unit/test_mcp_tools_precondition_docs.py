from __future__ import annotations

from src.event_store import EventStore
from src.mcp.server import LedgerMCPServer


REQUIRED_TOOLS = {
    "submit_application",
    "record_credit_analysis",
    "record_fraud_screening",
    "record_compliance_check",
    "generate_decision",
    "record_human_review",
    "start_agent_session",
    "run_integrity_check",
}


def test_required_tools_expose_precondition_documentation_fields() -> None:
    server = LedgerMCPServer(EventStore(dsn="postgresql://localhost/test"))

    tool_map = {tool.name: tool for tool in server.list_tools()}
    assert REQUIRED_TOOLS.issubset(tool_map.keys())

    for tool_name in REQUIRED_TOOLS:
        definition = tool_map[tool_name]
        assert definition.preconditions
        for item in definition.preconditions:
            assert isinstance(item.get("id"), str)
            assert item["id"].strip()
            assert isinstance(item.get("description"), str)
            assert item["description"].strip()
            assert isinstance(item.get("suggested_next_tools"), list)
