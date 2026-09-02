"""Compile portable command declarations to the OpenCode configuration shape."""
from __future__ import annotations

from ...api.commands import Command


def command_config(command: Command) -> dict:
    """Return the configuration accepted by OpenCode's ``command`` section."""
    return command.as_config()


__all__ = ["command_config"]
