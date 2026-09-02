"""Read legacy application metadata from generated OpenCode configuration."""
from __future__ import annotations

import json
from pathlib import Path


def _titleize(name: str) -> str:
    return " ".join(word.capitalize() for word in name.replace("-", " ").split())


def load_agents(project_root: Path) -> list[dict]:
    """Read display metadata from the application's ``opencode.json``."""
    config_path = Path(project_root) / "opencode.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    agents = config.get("agent", {}) or {}
    return [
        {
            "name": name,
            "label": (spec or {}).get("label") or _titleize(name),
            "description": (spec or {}).get("description", ""),
        }
        for name, spec in agents.items()
    ]


def default_model(project_root: Path) -> str:
    """Return the application's configured default model string, or empty."""
    config_path = Path(project_root) / "opencode.json"
    try:
        return json.loads(config_path.read_text(encoding="utf-8")).get("model", "")
    except Exception:
        return ""


__all__ = ["default_model", "load_agents"]
