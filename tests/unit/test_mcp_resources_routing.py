from __future__ import annotations

import pytest

from src.event_store import EventStore
from src.mcp.resources import MCPResources
from src.models.events import DomainError


@pytest.mark.asyncio
async def test_unsupported_resource_uri_raises_domain_error() -> None:
    resources = MCPResources(EventStore(dsn="postgresql://localhost/test"))

    with pytest.raises(DomainError, match="unsupported resource uri"):
        await resources.read("ledger://unsupported/path")


def test_resource_templates_include_required_surface() -> None:
    resources = MCPResources(EventStore(dsn="postgresql://localhost/test"))

    templates = sorted(template.uri_template for template in resources.list_templates())
    assert templates == sorted(
        [
            "ledger://applications/{id}",
            "ledger://applications/{id}/compliance",
            "ledger://applications/{id}/audit-trail",
            "ledger://agents/{id}/performance",
            "ledger://agents/{id}/sessions/{session_id}",
            "ledger://ledger/health",
        ]
    )
