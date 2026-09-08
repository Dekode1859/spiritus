"""Spiritus desktop composition root.

This module connects the agent runtime, application bridge, and selected UI
surface. PyWebView-specific rendering lives in ``application.py``; the
framework-neutral bridge transport lives in ``ui.core.transport``.
"""
from __future__ import annotations

import asyncio
import atexit
import os
import sys

from ...agents.adapters.opencode.server import OpenCodeServer
from ...agents.core.runtime import create_runtime
from ...agents.core.tracing import Diagnostics
from ...shared.subproc import dispatch_child
from ..api.config import AppConfig
from ..core import paths
from ..core.lifecycle import ShutdownCoordinator
from ..core.runtime import ApplicationRuntime
from ..core.transport import UiServer as _UiServer
from ..core.transport import make_ui_handler as _make_ui_handler
from ..core.transport import parse_multipart_files as _parse_multipart_files
from ..core.transport import start_ui_server as _start_ui_server
from .application import PyWebViewApplication
from .native_bridge import PyWebViewBridgeService


def _load_env(config: AppConfig):
    """Load .env into os.environ before anything else reads it."""
    for env_path in paths.env_candidates(config.app_root, config.app_id):
        if env_path.exists():
            with open(env_path) as handle:
                for line in handle:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        value = value.strip().strip('"').strip("'")
                        os.environ.setdefault(key, value)
            break


def _set_app_name(title: str):
    """Best-effort: set the macOS menu-bar app name in dev runs."""
    if paths.is_bundled():
        return
    try:
        from Foundation import NSBundle

        info = NSBundle.mainBundle().infoDictionary()
        info["CFBundleName"] = title
        info["CFBundleDisplayName"] = title
    except Exception:
        pass


def run(config: AppConfig):
    """Boot a Spiritus application and block in its selected UI surface."""
    dispatch_child()

    from ..api.app import App

    agent_runtime = None
    if isinstance(config, App):
        agent_runtime = create_runtime(config)
        config = config.to_config()
    if not isinstance(config, AppConfig):
        raise TypeError("run() expects an App or AppConfig")

    config.apply_bundle_environment()
    from ..core.bridge import Bridge

    lifecycle = ShutdownCoordinator()
    atexit.register(lifecycle.stop_once)

    _load_env(config)
    _set_app_name(config.app_title)

    project_root = paths.project_root(config.app_root, config.app_id)
    native_server = None
    if agent_runtime is not None:
        try:
            asyncio.run(agent_runtime.start())
        except RuntimeError as exc:
            print(f"[spiritus] WARNING: {exc}", file=sys.stderr)
            print(
                "[spiritus] Continuing without OpenCode — chat will not function.",
                file=sys.stderr,
            )
        lifecycle.add(lambda: asyncio.run(agent_runtime.stop()))
    else:
        native_server = OpenCodeServer(
            project_root,
            port_env_var=config.env_port_var,
        )
        lifecycle.add(native_server.stop)

    if agent_runtime is None:
        try:
            native_server.start()
        except RuntimeError as exc:
            print(f"[spiritus] WARNING: {exc}", file=sys.stderr)
            print("OpenCode unavailable — chat will not function.", file=sys.stderr)

    bridge_cls = config.bridge_cls or Bridge
    if agent_runtime is not None:
        bridge_backend = agent_runtime.desktop_backend
    else:
        from ...agents.adapters.opencode.bridge import OpenCodeBridgeAdapter

        bridge_backend = OpenCodeBridgeAdapter(
            native_server,
            project_root,
            engine_directory=config.engine_directory,
        )

    diagnostics = Diagnostics(project_root / ".spiritus", config.diagnostic_policy)
    bridge = bridge_cls(
        config,
        bridge_backend,
        diagnostics,
        native=PyWebViewBridgeService(config),
    )

    surface = PyWebViewApplication(
        config,
        bridge,
        ui_server_factory=_start_ui_server,
    )
    set_capabilities = getattr(bridge, "set_capabilities", None)
    if set_capabilities is not None:
        set_capabilities(surface.capabilities)
    application = ApplicationRuntime(surface, bridge)
    lifecycle.add(application.stop)
    try:
        application.run()
    finally:
        lifecycle.stop_once()


__all__ = [
    "_UiServer",
    "_load_env",
    "_make_ui_handler",
    "_parse_multipart_files",
    "_set_app_name",
    "_start_ui_server",
    "run",
]
