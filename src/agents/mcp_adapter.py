from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.mcp.server import LedgerMCPServer


@dataclass
class MCPAdapter:
    _server: LedgerMCPServer
    call_history: list[dict[str, Any]] = field(default_factory=list)

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = await self._server.call_tool(name, arguments)
        self.call_history.append({"type": "tool", "name": name, "arguments": arguments, "result": result})
        return result

    async def read_resource(self, uri: str) -> dict[str, Any]:
        result = await self._server.read_resource(uri)
        self.call_history.append({"type": "resource", "uri": uri, "result": result})
        return result
