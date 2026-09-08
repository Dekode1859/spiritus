"""Platform-independent composition for a desktop application runtime."""
from __future__ import annotations

from typing import Any

from ..api.runtime import ApplicationCapabilities, ApplicationSurface
from ..api.window import Window


class ApplicationRuntime:
    """Compose a bridge with a concrete rendering surface.

    The surface may be PyWebView today or another frontend adapter later. The
    bridge is a separate application service and the agent runtime is not part
    of this class; callers compose that service at the application boundary.
    """

    def __init__(self, surface: ApplicationSurface, bridge: Any):
        self._surface = surface
        self._bridge = bridge

    @property
    def bridge(self) -> Any:
        return self._bridge

    @property
    def capabilities(self) -> ApplicationCapabilities:
        return self._surface.capabilities

    @property
    def window(self) -> Window | None:
        return self._surface.window

    def run(self) -> None:
        self._surface.run()

    def stop(self) -> None:
        self._surface.stop()


__all__ = ["ApplicationRuntime"]
