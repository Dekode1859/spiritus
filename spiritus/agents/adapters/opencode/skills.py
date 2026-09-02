"""Compile portable packaged skills into OpenCode's discovery directory."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from ...api.skills import Skill


def render_skill(skill: Skill) -> str:
    """Render one portable declaration as an OpenCode-compatible ``SKILL.md``."""
    frontmatter = [
        "---",
        f"name: {skill.name}",
        f"description: {json.dumps(skill.description, ensure_ascii=False)}",
    ]
    if skill.license:
        frontmatter.append(f"license: {json.dumps(skill.license, ensure_ascii=False)}")
    if skill.compatibility:
        frontmatter.append(
            f"compatibility: {json.dumps(skill.compatibility, ensure_ascii=False)}"
        )
    if skill.metadata:
        frontmatter.append("metadata:")
        frontmatter.extend(
            f"  {json.dumps(key, ensure_ascii=False)}: "
            f"{json.dumps(value, ensure_ascii=False)}"
            for key, value in skill.metadata.items()
        )
    return "\n".join([*frontmatter, "---", "", skill.instructions, ""])


def compile_skill(skill: Skill, project_root: Path) -> Path:
    """Atomically install a skill for discovery by the OpenCode adapter."""
    directory = Path(project_root) / ".opencode" / "skills" / skill.name
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "SKILL.md"
    fd, temporary = tempfile.mkstemp(prefix=".skill-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(render_skill(skill))
        os.replace(temporary, target)
    except BaseException:
        try:
            Path(temporary).unlink()
        except OSError:
            pass
        raise
    return target


__all__ = ["compile_skill", "render_skill"]
