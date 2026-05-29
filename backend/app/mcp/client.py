from __future__ import annotations

import os
from typing import Any, Dict

import httpx

from .registry import ToolRegistry, default_registry


class MCPClient:
    def __init__(self, registry: ToolRegistry | None = None) -> None:
        self.server_url = os.getenv("MCP_SERVER_URL", "").strip()
        self.registry = registry or default_registry()

    def call(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if self.server_url:
            return self._call_remote(tool, args)
        return self.registry.call(tool, args)

    def _call_remote(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.server_url.rstrip('/')}/call"
        payload = {"tool": tool, "args": args}
        with httpx.Client(timeout=30) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data
