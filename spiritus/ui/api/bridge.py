"""Contracts shared by UI bridge transports and bridge implementations."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Protocol, runtime_checkable


class BridgeError(RuntimeError):
    """Structured error that a bridge transport can serialize safely."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "bridge_error",
        status: int = 500,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = dict(details or {})

    def to_payload(self) -> dict[str, Any]:
        return {
            "ok": False,
            "error": str(self),
            "error_code": self.code,
            "details": self.details,
        }


@runtime_checkable
class BridgeEndpoint(Protocol):
    """Minimum endpoint shape required by the UI request/event transport."""

    def get_config(self) -> Mapping[str, Any]: ...

    def session_events(self, session_id: str) -> Iterable[Mapping[str, Any]]: ...


__all__ = ["BridgeEndpoint", "BridgeError"]
