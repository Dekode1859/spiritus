"""Compile portable workspace grants into OpenCode permission policy."""
from __future__ import annotations

from pathlib import Path

from ...api.permissions import Access
from ...api.workspace import Workspace, WorkspaceAccess


def workspace_policy(
    workspace: Workspace,
    project_root: Path,
    grants: tuple[WorkspaceAccess, ...],
) -> tuple[dict[str, bool], dict]:
    """Return OpenCode tool and permission overrides for one agent."""
    known = set(workspace.folder_names)
    seen: set[str] = set()
    external: dict[str, str] = {"*": Access.DENY.value}
    enable_read = False
    enable_write = False
    root = workspace.root(project_root).resolve()

    for grant in grants:
        if grant.folder not in known:
            raise ValueError(f"unknown workspace folder {grant.folder!r}")
        if grant.folder in seen:
            raise ValueError(f"duplicate workspace access for {grant.folder!r}")
        seen.add(grant.folder)
        folder = (root / grant.folder).resolve()
        action = grant.access.value
        # OpenCode emits the immediate-parent wildcard for file access on
        # Windows. Include the directory itself and recursive descendants.
        external[str(folder)] = action
        external[str(folder / "*")] = action
        external[str(folder / "**")] = action
        enable_read = enable_read or grant.read
        enable_write = enable_write or grant.write

    tools: dict[str, bool] = {}
    permissions: dict = {"external_directory": external}
    if enable_read:
        tools["read"] = True
        permissions["read"] = Access.ALLOW.value
    if enable_write:
        for name in ("edit", "write", "apply_patch"):
            tools[name] = True
        permissions["edit"] = Access.ALLOW.value
    return tools, permissions


__all__ = ["workspace_policy"]
