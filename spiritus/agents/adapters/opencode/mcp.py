"""Compile portable MCP declarations to the OpenCode configuration shape."""
from __future__ import annotations

from ...integrations.mcp import MCPServer


def mcp_config(server: MCPServer) -> dict:
    """Return the configuration accepted by OpenCode's ``mcp`` section."""
    return server.as_config()


__all__ = ["mcp_config"]
