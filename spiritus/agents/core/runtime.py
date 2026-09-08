"""Spiritus-owned agent runtime composition over a replaceable adapter."""
from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from ..api.runtime import RuntimeAdapter, RuntimeCapabilities
from .persistence import ApprovalAuditLog, SessionStore
from .sessions import RunManager, SessionManager
from .tracing import Diagnostics

RuntimeFactory = Callable[[Any], RuntimeAdapter]
ConfigurationFactory = Callable[[Any], Mapping[str, Any]]

_default_factory: RuntimeFactory | None = None
_default_configuration: ConfigurationFactory | None = None


def register_default_runtime(
    factory: RuntimeFactory,
    *,
    configuration: ConfigurationFactory,
) -> None:
    """Register the process-level default adapter at the composition root.

    Core owns the registry shape; concrete harness packages register themselves
    during Spiritus package initialization. Public application code therefore
    does not import a provider-specific adapter merely to obtain a runtime.
    """
    global _default_factory, _default_configuration
    _default_factory = factory
    _default_configuration = configuration


def create_runtime(app: Any) -> AgentRuntime:
    if _default_factory is None:
        raise RuntimeError("no agent runtime adapter has been registered")
    app.apply_bundle_environment()
    return AgentRuntime(app, _default_factory(app))


def default_runtime_configuration(app: Any) -> dict:
    if _default_configuration is None:
        raise RuntimeError("no agent runtime adapter has been registered")
    app.apply_bundle_environment()
    return dict(_default_configuration(app))


def prepare_default_runtime(app: Any) -> Path:
    if _default_factory is None:
        raise RuntimeError("no agent runtime adapter has been registered")
    app.apply_bundle_environment()
    adapter = _default_factory(app)
    return adapter.prepare() or app.project_root / "opencode.json"


class AgentRuntime:
    """Spiritus runtime lifecycle and orchestration over one harness adapter."""

    def __init__(self, app: Any, adapter: RuntimeAdapter):
        app.apply_bundle_environment()
        self.app = app
        self.adapter = adapter
        self.sessions: SessionManager | None = None
        self.audit: ApprovalAuditLog | None = None
        self.diagnostics: Diagnostics | None = None
        self.traces = None
        self.runs: RunManager | None = None
        self._started = False

    @property
    def capabilities(self) -> RuntimeCapabilities:
        return self.adapter.capabilities

    @property
    def desktop_backend(self) -> Any:
        """Return the UI-facing backend supplied by the selected adapter."""
        return self.adapter.desktop_backend

    @property
    def started(self) -> bool:
        return self._started

    async def start(self) -> AgentRuntime:
        if self.started:
            return self
        await asyncio.to_thread(self.adapter.start)
        agents = {agent.name: agent for agent in self.app.agents}
        root = self.app.project_root / ".spiritus"
        store = SessionStore(root)
        audit = ApprovalAuditLog(root)
        diagnostics = Diagnostics(root, self.app.diagnostic_policy)
        self.audit = audit
        self.diagnostics = diagnostics
        self.traces = diagnostics.traces
        self.sessions = SessionManager(
            self.adapter,
            agents,
            self.app.default_agent,
            store,
            audit,
            {command.name: command for command in self.app.commands},
            diagnostics=diagnostics,
        )
        self.runs = RunManager(self.sessions)
        self._started = True
        return self

    async def stop(self) -> None:
        self.sessions = None
        self.audit = None
        self.traces = None
        self.runs = None
        self.diagnostics = None
        self._started = False
        await asyncio.to_thread(self.adapter.stop)

    async def __aenter__(self) -> AgentRuntime:
        return await self.start()

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.stop()

    def require_sessions(self) -> SessionManager:
        if self.sessions is None:
            raise RuntimeError("agent runtime has not been started")
        return self.sessions


__all__ = [
    "AgentRuntime",
    "create_runtime",
    "default_runtime_configuration",
    "prepare_default_runtime",
    "register_default_runtime",
]
