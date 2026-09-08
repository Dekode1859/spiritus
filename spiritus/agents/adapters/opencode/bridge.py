"""OpenCode-specific desktop bridge backend.

The UI bridge consumes this small backend shape and remains unaware of
OpenCode's HTTP, SSE, provider, and restart details.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import config as agents_config
from . import providers
from .client import OpenCodeClient
from .events import EventNormalizer


class OpenCodeBridgeAdapter:
    """Adapt OpenCode's desktop-facing operations for the generic UI bridge."""

    def __init__(
        self,
        server: Any,
        project_root: Path,
        *,
        engine_directory: Path | None = None,
    ):
        self.server = server
        self.project_root = Path(project_root)
        self.engine_directory = engine_directory

    @property
    def port(self) -> int | None:
        return self.server.port

    @property
    def home_dir(self) -> Path:
        return self.server.home_dir

    def client(self) -> OpenCodeClient:
        if not self.port:
            raise RuntimeError("runtime server is not running")
        return OpenCodeClient(
            self.port,
            directory=self.engine_directory or self.project_root,
        )

    def load_agents(self) -> list[dict]:
        return agents_config.load_agents(self.project_root)

    def default_model(self) -> str:
        return agents_config.default_model(self.project_root)

    def events(self, session_id: str):
        normalizer = EventNormalizer(session_id)
        for envelope in self.client().events():
            yield normalizer.feed(envelope)

    def get_providers(self) -> dict:
        return providers.list_providers(self.port)

    def _restart_after(self, action) -> dict:
        try:
            extra = action() or {}
            self.server.stop()
            new_port = self.server.start()
            return {"ok": True, "port": new_port, **extra}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def save_provider_key(self, provider_id: str, api_key: str) -> dict:
        return self._restart_after(
            lambda: providers.save_key(self.home_dir, provider_id, api_key)
        )

    def remove_provider_key(self, provider_id: str) -> dict:
        return self._restart_after(
            lambda: providers.remove_key(self.home_dir, provider_id)
        )

    def set_default_model(self, provider_id: str, model_id: str) -> dict:
        return self._restart_after(
            lambda: {
                "model": providers.set_default_model(
                    self.project_root, provider_id, model_id
                )["model"]
            }
        )


__all__ = ["OpenCodeBridgeAdapter"]
