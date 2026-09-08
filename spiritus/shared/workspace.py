"""Workspace path policy shared by agent permissions and desktop storage."""
from __future__ import annotations

import os
from pathlib import Path


def resolve_workspace(project_root: Path, dirname: str) -> Path:
    override = (
        os.environ.get("SPIRITUS_WORKSPACE_PATH", "").strip()
        or os.environ.get("WORKSPACE_PATH", "").strip()
    )
    return Path(override) if override else Path(project_root) / dirname
