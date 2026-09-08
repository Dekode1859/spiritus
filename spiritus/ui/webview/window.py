"""Application-facing wrapper around a PyWebView-backed window."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..api.window import WindowState


class WindowController:
    """Expose stable window operations without leaking the PyWebView object."""

    def __init__(self, window: Any) -> None:
        self._window = window
        self._state = WindowState()

    @property
    def state(self) -> WindowState:
        """Return portable state tracked independently of PyWebView internals."""
        return self._state

    def show(self) -> None:
        self._window.show()
        self._state = WindowState(
            visible=True,
            minimized=self._state.minimized,
            maximized=self._state.maximized,
            fullscreen=self._state.fullscreen,
        )

    def hide(self) -> None:
        self._window.hide()
        self._state = WindowState(
            visible=False,
            minimized=self._state.minimized,
            maximized=self._state.maximized,
            fullscreen=self._state.fullscreen,
        )

    def minimize(self) -> None:
        self._window.minimize()
        self._state = WindowState(
            visible=self._state.visible,
            minimized=True,
            maximized=False,
            fullscreen=self._state.fullscreen,
        )

    def maximize(self) -> None:
        self._window.maximize()
        self._state = WindowState(
            visible=self._state.visible,
            minimized=False,
            maximized=True,
            fullscreen=self._state.fullscreen,
        )

    def restore(self) -> None:
        self._window.restore()
        self._state = WindowState(
            visible=self._state.visible,
            minimized=False,
            maximized=False,
            fullscreen=self._state.fullscreen,
        )

    def resize(self, width: int, height: int) -> None:
        self._window.resize(width, height)

    def move(self, x: int, y: int) -> None:
        self._window.move(x, y)

    def set_title(self, title: str) -> None:
        self._window.set_title(title)

    def toggle_fullscreen(self) -> None:
        self._window.toggle_fullscreen()
        self._state = WindowState(
            visible=self._state.visible,
            minimized=self._state.minimized,
            maximized=self._state.maximized,
            fullscreen=not self._state.fullscreen,
        )

    def load_url(self, url: str) -> None:
        self._window.load_url(url)

    def evaluate_js(self, script: str) -> Any:
        return self._window.evaluate_js(script)

    def close(self) -> None:
        destroy = getattr(self._window, "destroy", None)
        if destroy is not None:
            destroy()
        else:
            self._window.hide()
        self._state = WindowState(
            visible=False,
            minimized=self._state.minimized,
            maximized=self._state.maximized,
            fullscreen=self._state.fullscreen,
        )

    def on(self, event: str, callback: Callable[..., Any]) -> None:
        """Subscribe to a documented PyWebView window event."""
        events = self._window.events
        signal = getattr(events, event)
        signal += callback
        setattr(events, event, signal)


__all__ = ["WindowController"]
