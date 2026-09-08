"""Platform-neutral desktop window contracts."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class WindowState:
    """Portable state tracked by a Spiritus application window."""

    visible: bool = False
    minimized: bool = False
    maximized: bool = False
    fullscreen: bool = False


@runtime_checkable
class Window(Protocol):
    """Stable window operations exposed to application code and bridges."""

    @property
    def state(self) -> WindowState: ...

    def show(self) -> None: ...

    def hide(self) -> None: ...

    def minimize(self) -> None: ...

    def maximize(self) -> None: ...

    def restore(self) -> None: ...

    def resize(self, width: int, height: int) -> None: ...

    def move(self, x: int, y: int) -> None: ...

    def set_title(self, title: str) -> None: ...

    def toggle_fullscreen(self) -> None: ...

    def load_url(self, url: str) -> None: ...

    def evaluate_js(self, script: str) -> Any: ...

    def close(self) -> None: ...

    def on(self, event: str, callback: Callable[..., Any]) -> None: ...


__all__ = ["Window", "WindowState"]
