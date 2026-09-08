"""Implementation-neutral typed tool contracts."""
from __future__ import annotations

import asyncio
import inspect
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, is_dataclass
from typing import Any

import jsonschema

from .permissions import Access

_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")


@dataclass(frozen=True, slots=True)
class ToolContext:
    session_id: str = ""
    message_id: str = ""
    agent: str = ""
    directory: str = ""
    worktree: str = ""

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> ToolContext:
        return cls(
            session_id=str(payload.get("sessionID", "")),
            message_id=str(payload.get("messageID", "")),
            agent=str(payload.get("agent", "")),
            directory=str(payload.get("directory", "")),
            worktree=str(payload.get("worktree", "")),
        )


@dataclass(frozen=True, slots=True)
class Tool:
    """A validated Python callable exposed to selected agents."""

    name: str
    description: str
    input_schema: Mapping[str, Any]
    handler: Callable[..., Any]
    access: Access | str = Access.ALLOW
    output_schema: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        name = self.name.strip()
        if not _TOOL_NAME.fullmatch(name):
            raise ValueError(
                "tool name must start with a lowercase letter and contain only "
                "lowercase letters, digits, '-' or '_'"
            )
        description = self.description.strip()
        if not description:
            raise ValueError("tool description cannot be empty")
        schema = dict(self.input_schema)
        jsonschema.Draft202012Validator.check_schema(schema)
        if schema.get("type") != "object":
            raise ValueError("tool input_schema must describe a JSON object")
        if not callable(self.handler):
            raise TypeError("tool handler must be callable")
        if self.output_schema is not None:
            jsonschema.Draft202012Validator.check_schema(dict(self.output_schema))
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "input_schema", schema)
        object.__setattr__(self, "access", Access.parse(self.access))
        if self.output_schema is not None:
            object.__setattr__(self, "output_schema", dict(self.output_schema))

    def invoke(self, arguments: Mapping[str, Any], context: ToolContext) -> Any:
        value = dict(arguments)
        jsonschema.validate(value, dict(self.input_schema))
        signature = inspect.signature(self.handler)
        try:
            signature.bind(value, context)
        except TypeError:
            try:
                signature.bind(value)
            except TypeError as exc:
                raise TypeError(
                    "tool handlers must accept (arguments) or (arguments, context)"
                ) from exc
            result = self.handler(value)
        else:
            result = self.handler(value, context)
        if inspect.isawaitable(result):
            result = asyncio.run(result)
        if is_dataclass(result) and not isinstance(result, type):
            result = asdict(result)
        if self.output_schema is not None:
            jsonschema.validate(result, dict(self.output_schema))
        # Fail at the Python boundary, not later inside the generated JS shim.
        json.dumps(result, ensure_ascii=False)
        return result


__all__ = ["Tool", "ToolContext"]
