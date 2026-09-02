"""Enforce the canonical four-domain package architecture."""
from __future__ import annotations

import importlib
from pathlib import Path

import spiritus


def test_spiritus_contains_only_four_domain_directories():
    package_root = Path(spiritus.__file__).resolve().parent
    directories = {
        path.name
        for path in package_root.iterdir()
        if path.is_dir() and path.name != "__pycache__"
    }

    assert directories == {"agents", "distribution", "shared", "ui"}


def test_package_root_contains_only_entrypoint_modules():
    package_root = Path(spiritus.__file__).resolve().parent
    modules = {path.name for path in package_root.glob("*.py")}

    assert modules == {"__init__.py", "__main__.py"}


def test_canonical_domain_modules_import():
    names = (
        "spiritus.agents.api.agent",
        "spiritus.agents.api.events",
        "spiritus.agents.api.tools",
        "spiritus.agents.core.sessions",
        "spiritus.agents.adapters.opencode.client",
        "spiritus.agents.integrations.mcp",
        "spiritus.ui.api.app",
        "spiritus.ui.core.bridge",
        "spiritus.ui.webview.shell",
        "spiritus.distribution.bundling",
        "spiritus.distribution.updates",
        "spiritus.shared.resources",
        "spiritus.shared.subproc",
    )

    for name in names:
        importlib.import_module(name)
