"""Composition facade for the Spiritus UI endpoint.

The facade owns application configuration, capability discovery, and window
attachment. Agent, workspace, and platform-native operations are composed from
dedicated services so their ownership is visible and independently replaceable.
"""
from __future__ import annotations

from typing import Any

from ...agents.core.tracing import Diagnostics
from ..api.config import AppConfig
from ..api.runtime import (
    DEFAULT_APPLICATION_CAPABILITIES,
    ApplicationCapabilities,
)
from ..api.window import Window
from . import filesystem as storage
from . import paths
from .agent_bridge import AgentBridgeService
from .workspace_bridge import WorkspaceBridgeService


class Bridge:
    """Compose the endpoint services exposed to the frontend."""

    def __init__(
        self,
        config: AppConfig,
        backend: Any,
        diagnostics: Diagnostics | None = None,
        capabilities: ApplicationCapabilities | None = None,
        native: Any | None = None,
    ):
        self._config = config
        self._backend = backend
        self._window: Window | None = None
        self._capabilities = capabilities or DEFAULT_APPLICATION_CAPABILITIES
        self._project_root = paths.project_root(config.app_root, config.app_id)
        workspace = paths.workspace_path(
            config.app_root, config.app_id, config.workspace_dirname
        )
        storage.ensure_dirs(workspace, config.folder_names())
        self.diagnostics = diagnostics or Diagnostics(
            self._project_root / ".spiritus", config.diagnostic_policy
        )
        self._agent = AgentBridgeService(config, backend, self.diagnostics)
        self._workspace_service = WorkspaceBridgeService(config, workspace)
        self._native_service = native

    def attach_window(self, window: Window) -> None:
        """Attach the runtime-owned window after the surface creates it."""
        self._window = window

    @property
    def window(self) -> Window | None:
        """The application window, available after runtime startup."""
        return self._window

    @property
    def agent(self) -> AgentBridgeService:
        """Agent/session operations composed into this endpoint."""
        return self._agent

    @property
    def workspace(self) -> WorkspaceBridgeService:
        """Application-owned workspace operations composed into this endpoint."""
        return self._workspace_service

    @property
    def native(self) -> Any | None:
        """Selected platform-native operations, when the surface provides them."""
        return self._native_service

    def get_config(self) -> dict:
        """Return application configuration needed by the frontend."""
        return {
            "opencode_port": self._backend.port,
            "workspace_path": str(self._workspace_service.workspace_root),
            "project_path": str(self._project_root),
            "app_title": self._config.app_title,
            "app_id": self._config.app_id,
            "workspace_folders": self._config.folders_payload(),
            "agents": self._backend.load_agents(),
            "default_model": self._backend.default_model(),
            "default_agent": self._config.default_agent,
            "default_capture_folder": self._config.default_capture_folder,
            "desktop_capabilities": self._capabilities.to_payload(),
        }

    def get_capabilities(self) -> dict:
        """Return application runtime capabilities available to the UI."""
        return self._capabilities.to_payload()

    def set_capabilities(self, capabilities: ApplicationCapabilities) -> None:
        """Bind concrete application capabilities after surface selection."""
        self._capabilities = capabilities

    def __getattr__(self, name: str) -> Any:
        """Resolve endpoint methods from the composed services."""
        if name.startswith("_"):
            raise AttributeError(name)
        for service_name in ("_agent", "_workspace_service", "_native_service"):
            service = self.__dict__.get(service_name)
            if service is None:
                continue
            try:
                return getattr(service, name)
            except AttributeError:
                continue
        raise AttributeError(name)

    def __dir__(self) -> list[str]:
        """Expose delegated methods to PyWebView's JavaScript API discovery."""
        names = set(super().__dir__())
        for service_name in ("_agent", "_workspace_service", "_native_service"):
            service = self.__dict__.get(service_name)
            if service is not None:
                names.update(name for name in dir(service) if not name.startswith("_"))
        return sorted(names)


__all__ = ["Bridge"]
