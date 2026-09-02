"""Writable application path resolution for development and frozen runs.

The application supplies ``app_id`` via ``AppConfig``. Spiritus hardcodes no
application name.

Dev layout:    app_root / opencode.json, workspace/ ...
Bundle layout: sys._MEIPASS (read-only extracted resources)
               app_data_dir(app_id) (writable user data, per-platform)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from ...shared.resources import bundle_root, is_bundled, resource_path

__all__ = [
    "app_data_dir",
    "bundle_root",
    "env_candidates",
    "is_bundled",
    "project_root",
    "resource_path",
    "workspace_path",
]

def app_data_dir(app_id: str) -> Path:
    """Writable directory for application user data, in the platform's own place.

    A bundled app cannot keep user data beside itself: an installer may put it
    somewhere the user cannot write (``Program Files``, ``/Applications``), and
    uninstalling would take the data with it. Every desktop platform nominates a
    directory for this and they do not agree, so the choice is made here rather
    than assumed. Using the wrong one does not raise — it silently scatters user
    data to a path no OS convention knows about, and nothing looks wrong until
    somebody goes looking for their files.

        Windows   %LOCALAPPDATA%\\<app_id>
        macOS     ~/Library/Application Support/<app_id>
        Linux     $XDG_DATA_HOME/<app_id>, else ~/.local/share/<app_id>

    Dev runs never reach this: ``project_root`` returns the application root.
    """
    if sys.platform == "win32":
        # Set on every supported Windows, but a service or a stripped
        # environment can omit it; the documented default stands in.
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")

    override = os.environ.get("SPIRITUS_CONFIG_DIR", "").strip()
    if override:
        configured = Path(override)
        d = configured if configured.is_absolute() else base / configured
    else:
        d = base / app_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def project_root(app_root: Path, app_id: str) -> Path:
    """Where the application's OpenCode configuration and workspace live."""
    if is_bundled():
        return app_data_dir(app_id)
    return Path(app_root)


def workspace_path(app_root: Path, app_id: str, dirname: str) -> Path:
    """Resolve the application's workspace root, honoring WORKSPACE_PATH.

    ``dirname`` and any folder semantics are supplied by the application;
    Spiritus only joins paths and ensures the root exists.
    """
    env_ws = (
        os.environ.get("SPIRITUS_WORKSPACE_PATH", "").strip()
        or os.environ.get("WORKSPACE_PATH", "").strip()
    )
    if env_ws:
        p = Path(env_ws)
    else:
        p = project_root(app_root, app_id) / dirname
    p.mkdir(parents=True, exist_ok=True)
    return p


def env_candidates(app_root: Path, app_id: str) -> list[Path]:
    """Ordered list of .env locations to try."""
    if is_bundled():
        return [
            app_data_dir(app_id) / ".env",
            Path(sys._MEIPASS) / ".env",
        ]
    return [Path(app_root) / ".env"]
