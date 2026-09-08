"""Provider-neutral contracts for Spiritus agent runtimes."""
from __future__ import annotations

import threading
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from .events import SpiritusEvent
from .models import Model


@dataclass(frozen=True, slots=True)
class RuntimeCapabilities:
    """Capabilities a concrete runtime adapter exposes to Spiritus core."""

    prompt: bool = True
    steer: bool = False
    abort: bool = True
    event_stream: bool = True
    structured_output: bool = False
    commands: bool = False
    approvals: bool = False
    native: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True, slots=True)
class PermissionPolicy:
    """Portable permission defaults and named resource overrides."""

    default: str = "deny"
    resources: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ContextPolicy:
    """Portable context/compaction preferences for a runtime session."""

    compaction: str = "auto"
    max_tokens: int | None = None
    preserve_recent_messages: int = 8


@dataclass(frozen=True, slots=True)
class Message:
    """A normalized runtime message independent of a harness payload shape."""

    id: str
    session_id: str
    role: str
    parts: tuple[dict, ...]
    agent: str = ""
    model: Model | None = None
    structured: Any = None
    error: Any = None
    parent_id: str = ""
    command: str = ""
    command_arguments: str = ""

    @property
    def text(self) -> str:
        return "".join(
            part.get("text", "")
            for part in self.parts
            if part.get("type") == "text"
        )

    def to_store(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "parts": list(self.parts),
            "agent": self.agent,
            "model": str(self.model) if self.model else "",
            "structured": self.structured,
            "error": self.error,
            "parent_id": self.parent_id,
            "command": self.command,
            "command_arguments": self.command_arguments,
        }

    @classmethod
    def from_store(cls, payload: Mapping[str, Any]) -> Message:
        return cls(
            id=payload.get("id", ""),
            session_id=payload.get("session_id", ""),
            role=payload.get("role", ""),
            parts=tuple(payload.get("parts", [])),
            agent=payload.get("agent", ""),
            model=Model.parse(payload["model"]) if payload.get("model") else None,
            structured=payload.get("structured"),
            error=payload.get("error"),
            parent_id=payload.get("parent_id", ""),
            command=payload.get("command", ""),
            command_arguments=payload.get("command_arguments", ""),
        )


@dataclass(frozen=True, slots=True)
class SessionInfo:
    """Normalized metadata for one runtime session."""

    id: str
    title: str = ""
    parent_id: str | None = None


class RuntimeAdapterError(RuntimeError):
    """Transport or harness failure translated at an adapter boundary."""

    def __init__(self, message: str, *, status: int | None = None, data: Any = None):
        super().__init__(message)
        self.status = status
        self.data = data


_agent_compiler: Any = None
_skill_compiler: Any = None
_workspace_policy_compiler: Any = None


def register_runtime_compilers(
    *,
    agent: Any,
    skill: Any,
    workspace_policy: Any,
) -> None:
    """Register native compilers without coupling contracts to a harness."""
    global _agent_compiler, _skill_compiler, _workspace_policy_compiler
    _agent_compiler = agent
    _skill_compiler = skill
    _workspace_policy_compiler = workspace_policy


def compile_agent(agent_definition: Any, **kwargs: Any) -> dict:
    if _agent_compiler is None:
        raise RuntimeError("no agent runtime compiler has been registered")
    return _agent_compiler(agent_definition, **kwargs)


def compile_skill(skill_definition: Any, project_root: Path) -> Path:
    if _skill_compiler is None:
        raise RuntimeError("no skill runtime compiler has been registered")
    return _skill_compiler(skill_definition, project_root)


def compile_workspace_policy(
    workspace: Any,
    project_root: Path,
    grants: tuple[Any, ...],
) -> tuple[dict[str, bool], dict]:
    if _workspace_policy_compiler is None:
        raise RuntimeError("no workspace runtime compiler has been registered")
    return _workspace_policy_compiler(workspace, project_root, grants)


@runtime_checkable
class RuntimeAdapter(Protocol):
    """The narrow harness boundary consumed by Spiritus agent core."""

    capabilities: RuntimeCapabilities

    @property
    def desktop_backend(self) -> Any: ...

    @property
    def request_timeout(self) -> float: ...

    def prepare(self) -> Path | None: ...

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def create_session(self, body: dict) -> SessionInfo: ...

    def session(self, session_id: str) -> SessionInfo: ...

    def sessions(self) -> list[SessionInfo]: ...

    def delete_session(self, session_id: str) -> Any: ...

    def children(self, session_id: str) -> list[SessionInfo]: ...

    def abort(self, session_id: str) -> bool: ...

    def messages(self, session_id: str) -> list[Message]: ...

    def prompt(self, session_id: str, body: dict) -> Message: ...

    def prompt_async(self, session_id: str, body: dict) -> None: ...

    def command(self, session_id: str, body: dict) -> Message: ...

    def reply_permission(
        self,
        request_id: str,
        decision: str,
        *,
        message: str | None = None,
    ) -> None: ...

    def events(
        self,
        session_id: str,
        *,
        ready: threading.Event | None = None,
        stop: threading.Event | None = None,
    ) -> Iterator[SpiritusEvent]: ...


@runtime_checkable
class Runtime(Protocol):
    """Application-facing lifecycle shape implemented by Spiritus core."""

    @property
    def capabilities(self) -> RuntimeCapabilities: ...

    @property
    def desktop_backend(self) -> Any: ...

    async def start(self) -> Runtime: ...

    async def stop(self) -> None: ...

    def require_sessions(self) -> Any: ...


__all__ = [
    "ContextPolicy",
    "compile_agent",
    "compile_skill",
    "compile_workspace_policy",
    "Message",
    "PermissionPolicy",
    "Runtime",
    "RuntimeAdapter",
    "RuntimeAdapterError",
    "RuntimeCapabilities",
    "register_runtime_compilers",
    "SessionInfo",
]
