"""Read-only package and frozen-bundle resource lookup primitives."""
from __future__ import annotations

import sys
from pathlib import Path


def is_bundled() -> bool:
    return getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")


def bundle_root() -> Path:
    """Return the read-only root of a frozen bundle, or the package root."""
    if is_bundled():
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def resource_path(relative: str) -> Path:
    """Return one read-only resource path within the runtime bundle."""
    return bundle_root() / relative


__all__ = ["bundle_root", "is_bundled", "resource_path"]
