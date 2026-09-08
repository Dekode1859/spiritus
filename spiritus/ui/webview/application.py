"""PyWebView implementation of the Spiritus desktop application surface."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..api.config import AppConfig
from ..api.runtime import (
    DEFAULT_APPLICATION_CAPABILITIES,
    ApplicationCapabilities,
)
from ..core import paths
from ..core.transport import UiServer, start_ui_server
from .window import WindowController


class PyWebViewApplication:
    """Render one Spiritus bridge inside a PyWebView application window."""

    _capabilities = DEFAULT_APPLICATION_CAPABILITIES

    def __init__(
        self,
        config: AppConfig,
        bridge: Any,
        *,
        ui_server_factory: Callable[[str, Any], UiServer] = start_ui_server,
    ):
        self.config = config
        self.bridge = bridge
        self._ui_server_factory = ui_server_factory
        self._ui_server: UiServer | None = None
        self._window: WindowController | None = None
        self._stopped = False

    @property
    def capabilities(self) -> ApplicationCapabilities:
        return self._capabilities

    @property
    def window(self) -> WindowController | None:
        return self._window

    def start(self) -> WindowController:
        """Create the local bridge server and native window."""
        import webview

        if self._window is not None:
            return self._window
        ui_dir = (
            str(self.config.ui_dir)
            if self.config.ui_dir
            else str(paths.resource_path("ui/webview/assets"))
        )
        self._ui_server = self._ui_server_factory(ui_dir, self.bridge)
        try:
            raw_window = webview.create_window(
                title=self.config.app_title,
                url=f"http://127.0.0.1:{self._ui_server.port}/index.html",
                js_api=self.bridge,
                **self.config.resolved_window().create_window_kwargs(),
            )
            if raw_window is None:
                raise RuntimeError("PyWebView did not create the application window")
            self._window = WindowController(raw_window)
            attach_window = getattr(self.bridge, "attach_window", None)
            if attach_window is not None:
                attach_window(self._window)
            self._window.on("closed", self.stop)
            return self._window
        except BaseException:
            self.stop()
            raise

    def run(self) -> None:
        """Start the surface and enter the frontend event loop."""
        import webview

        self.start()
        try:
            webview.start(**self.config.resolved_webview().start_kwargs())
        finally:
            self.stop()

    def stop(self) -> None:
        """Stop the local bridge server; safe to call from every exit path."""
        if self._stopped:
            return
        self._stopped = True
        if self._ui_server is not None:
            self._ui_server.stop()


__all__ = ["PyWebViewApplication"]
