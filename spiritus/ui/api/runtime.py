"""Platform-neutral desktop/application runtime contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from .window import Window


@dataclass(frozen=True, slots=True)
class ApplicationCapabilities:
    """Capabilities exposed by one concrete desktop application runtime."""

    window: bool = True
    bridge: bool = True
    events: bool = True
    native: frozenset[str] = field(default_factory=frozenset)

    def to_payload(self) -> dict[str, Any]:
        return {
            "window": self.window,
            "bridge": self.bridge,
            "events": self.events,
            "native": sorted(self.native),
        }


DEFAULT_APPLICATION_CAPABILITIES = ApplicationCapabilities(
    native=frozenset({"html", "css", "javascript", "filesystem_dialogs", "external_urls"}),
)


@runtime_checkable
class ApplicationSurface(Protocol):
    """Concrete rendering surface used by the platform-independent runtime."""

    @property
    def capabilities(self) -> ApplicationCapabilities: ...

    @property
    def window(self) -> Window | None: ...

    def run(self) -> None: ...

    def stop(self) -> None: ...


@runtime_checkable
class ApplicationRuntime(Protocol):
    """Application lifecycle independent of PyWebView or another frontend."""

    @property
    def capabilities(self) -> ApplicationCapabilities: ...

    @property
    def bridge(self) -> Any: ...

    @property
    def window(self) -> Window | None: ...

    def run(self) -> None: ...

    def stop(self) -> None: ...


__all__ = [
    "ApplicationCapabilities",
    "ApplicationRuntime",
    "ApplicationSurface",
    "DEFAULT_APPLICATION_CAPABILITIES",
]
