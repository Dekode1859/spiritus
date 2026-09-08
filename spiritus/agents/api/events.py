"""Implementation-neutral events emitted by Spiritus agent runs."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .permissions import ApprovalDecision


@dataclass(frozen=True, slots=True)
class RunEvent:
    session_id: str


# Roadmap vocabulary; ``RunEvent`` remains the established public spelling.
SpiritusEvent = RunEvent


@dataclass(frozen=True, slots=True)
class RunStarted(RunEvent):
    pass


@dataclass(frozen=True, slots=True)
class TextDelta(RunEvent):
    message_id: str
    part_id: str
    text: str


@dataclass(frozen=True, slots=True)
class TextSnapshot(RunEvent):
    """Authoritative replacement when a raw snapshot diverges from deltas."""

    message_id: str
    part_id: str
    text: str


@dataclass(frozen=True, slots=True)
class RunCompleted(RunEvent):
    message_id: str
    structured: Any = None


@dataclass(frozen=True, slots=True)
class RunIdle(RunEvent):
    pass


@dataclass(frozen=True, slots=True)
class RunFailed(RunEvent):
    message: str
    data: Any = None


@dataclass(frozen=True, slots=True)
class ApprovalRequested(RunEvent):
    request_id: str
    permission: str
    patterns: tuple[str, ...]
    metadata: dict[str, Any]
    always: tuple[str, ...] = ()
    message_id: str = ""
    call_id: str = ""


@dataclass(frozen=True, slots=True)
class ApprovalResolved(RunEvent):
    request_id: str
    decision: ApprovalDecision


@dataclass(frozen=True, slots=True)
class ToolStarted(RunEvent):
    message_id: str
    part_id: str
    call_id: str
    tool: str
    arguments: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ToolProgress(RunEvent):
    message_id: str
    part_id: str
    call_id: str
    tool: str
    title: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ToolCompleted(RunEvent):
    message_id: str
    part_id: str
    call_id: str
    tool: str
    output: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ToolFailed(RunEvent):
    message_id: str
    part_id: str
    call_id: str
    tool: str
    error: str
    metadata: dict[str, Any]


__all__ = [
    "ApprovalRequested",
    "ApprovalResolved",
    "RunCompleted",
    "RunEvent",
    "RunFailed",
    "RunIdle",
    "RunStarted",
    "SpiritusEvent",
    "TextDelta",
    "TextSnapshot",
    "ToolCompleted",
    "ToolFailed",
    "ToolProgress",
    "ToolStarted",
]
