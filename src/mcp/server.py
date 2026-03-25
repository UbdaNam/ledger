from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.event_store import EventStore
from src.mcp.resources import MCPResourceTemplate, MCPResources
from src.mcp.tools import MCPToolDefinition, MCPTools


@dataclass(frozen=True)
class MCPRegistrationSummary:
    tool_count: int
    resource_count: int


class LedgerMCPServer:
    def __init__(self, event_store: EventStore) -> None:
        self._event_store = event_store
        self._tools = MCPTools(event_store)
        self._resources = MCPResources(event_store)

    @property
    def event_store(self) -> EventStore:
        return self._event_store

    def list_tools(self) -> list[MCPToolDefinition]:
        return self._tools.list_definitions()

    def list_resources(self) -> list[MCPResourceTemplate]:
        return self._resources.list_templates()

    def registration_summary(self) -> MCPRegistrationSummary:
        return MCPRegistrationSummary(
            tool_count=len(self.list_tools()),
            resource_count=len(self.list_resources()),
        )

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return await self._tools.call(name=name, arguments=arguments)

    async def read_resource(self, uri: str) -> dict[str, Any]:
        return await self._resources.read(uri=uri)
