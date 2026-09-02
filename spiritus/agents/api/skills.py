"""Portable packaged-skill declarations for the Spiritus agent API."""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from .permissions import Access

_SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass(frozen=True, slots=True)
class Skill:
    name: str
    description: str
    instructions: str
    access: Access | str = Access.ALLOW
    license: str = ""
    compatibility: str = "opencode"
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        name = self.name.strip()
        if len(name) > 64 or not _SKILL_NAME.fullmatch(name):
            raise ValueError(
                "skill name must be lowercase alphanumeric words separated by single '-'"
            )
        description = self.description.strip()
        if not description or len(description) > 1024:
            raise ValueError("skill description must contain 1 to 1024 characters")
        instructions = self.instructions.strip()
        if not instructions:
            raise ValueError("skill instructions cannot be empty")
        metadata = {str(key): str(value) for key, value in self.metadata.items()}
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "instructions", instructions)
        object.__setattr__(self, "access", Access.parse(self.access))
        object.__setattr__(self, "license", self.license.strip())
        object.__setattr__(self, "compatibility", self.compatibility.strip())
        object.__setattr__(self, "metadata", metadata)

    def compile(self, project_root: Path) -> Path:
        """Compile through the OpenCode adapter; retained for API compatibility."""
        from ..adapters.opencode.skills import compile_skill

        return compile_skill(self, project_root)


__all__ = ["Skill"]
