"""Compile portable agent declarations to OpenCode configuration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ...api.agent import Agent
from ...api.permissions import Access

_BUILTIN_TOOLS = (
    "invalid",
    "question",
    "bash",
    "read",
    "glob",
    "grep",
    "edit",
    "write",
    "task",
    "webfetch",
    "todowrite",
    "websearch",
    "skill",
    "apply_patch",
)
_BUILTIN_PERMISSIONS = (
    "read",
    "edit",
    "glob",
    "grep",
    "list",
    "bash",
    "task",
    "external_directory",
    "todowrite",
    "question",
    "webfetch",
    "websearch",
    "lsp",
    "doom_loop",
    "skill",
)


def agent_config(
    agent: Agent,
    *,
    resolved_tools: tuple[str, ...] | None = None,
    tool_overrides: Mapping[str, bool] | None = None,
    permission_overrides: Mapping[str, Any] | None = None,
) -> dict:
    """Return the configuration accepted by OpenCode's ``agent`` section."""
    selected_tools = agent.tools if resolved_tools is None else resolved_tools
    tool_policy = dict.fromkeys(_BUILTIN_TOOLS, False)
    # StructuredOutput is result transport, not an application capability.
    tool_policy["StructuredOutput"] = True
    tool_policy.update(dict.fromkeys(selected_tools, True))
    tool_policy.update(tool_overrides or {})
    permission: dict[str, Any] = dict.fromkeys(
        _BUILTIN_PERMISSIONS,
        Access.DENY.value,
    )
    permission.update(dict.fromkeys(selected_tools, Access.ALLOW.value))
    permission.update(permission_overrides or {})
    return {
        "description": agent.description,
        "mode": agent.mode,
        "prompt": agent.prompt,
        "model": str(agent.model),
        "tools": tool_policy,
        "permission": permission,
    }


__all__ = ["agent_config"]
