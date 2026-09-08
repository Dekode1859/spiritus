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
        "spiritus.agents.api.providers",
        "spiritus.agents.api.runtime",
        "spiritus.agents.api.tools",
        "spiritus.agents.adapters.opencode.bridge",
        "spiritus.agents.adapters.opencode.runtime",
        "spiritus.agents.adapters.opencode.tools",
        "spiritus.agents.adapters.opencode.events",
        "spiritus.agents.core.runtime",
        "spiritus.agents.core.sessions",
        "spiritus.agents.adapters.opencode.client",
        "spiritus.agents.integrations.mcp",
        "spiritus.ui.api.app",
        "spiritus.ui.api.bridge",
        "spiritus.ui.api.runtime",
        "spiritus.ui.api.window",
        "spiritus.ui.core.agent_bridge",
        "spiritus.ui.core.bridge",
        "spiritus.ui.core.runtime",
        "spiritus.ui.core.transport",
        "spiritus.ui.core.workspace_bridge",
        "spiritus.ui.webview.application",
        "spiritus.ui.webview.native_bridge",
        "spiritus.ui.webview.shell",
        "spiritus.distribution.bundling",
        "spiritus.distribution.updates",
        "spiritus.shared.resources",
        "spiritus.shared.subproc",
    )

    for name in names:
        importlib.import_module(name)


def test_spiritus_owned_layers_do_not_import_harness_adapters():
    package_root = Path(spiritus.__file__).resolve().parent
    roots = (
        package_root / "agents" / "api",
        package_root / "agents" / "core",
        package_root / "ui" / "api",
        package_root / "ui" / "core",
    )

    for root in roots:
        for source in root.rglob("*.py"):
            assert "adapters.opencode" not in source.read_text(encoding="utf-8"), source


def test_ui_core_does_not_import_the_webview_framework_at_module_scope():
    package_root = Path(spiritus.__file__).resolve().parent
    for source in (package_root / "ui" / "core").rglob("*.py"):
        text = source.read_text(encoding="utf-8")
        assert "\nimport webview" not in text, source
        assert "\nfrom ..webview" not in text, source
