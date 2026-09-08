"""Application-owned workspace operations exposed through the UI endpoint."""
from __future__ import annotations

from pathlib import Path

from ..api.config import AppConfig
from . import filesystem as storage


class WorkspaceBridgeService:
    """Keep generic workspace CRUD separate from window and agent concerns."""

    def __init__(self, config: AppConfig, workspace_root: Path):
        self._config = config
        self.workspace_root = workspace_root

    def workspace_tree(self) -> dict:
        """Folder tree with counts. Folder list is application-defined."""
        tree = {}
        for folder in self._config.workspace_folders:
            tree[folder.name] = {
                "count": storage.count_dir(self.workspace_root, folder.name),
                "path": folder.name,
                "icon": folder.icon,
                "label": folder.display(),
            }
        return tree

    def workspace_list(self, folder: str = "") -> list:
        return storage.list_dir(self.workspace_root, folder)

    def workspace_read(self, rel_path: str) -> dict:
        return storage.read(self.workspace_root, rel_path)

    def workspace_write(self, rel_path: str, content: str) -> dict:
        return storage.write(self.workspace_root, rel_path, content)

    def workspace_delete(self, rel_path: str) -> dict:
        return storage.delete(self.workspace_root, rel_path)

    def workspace_new_note_path(self, title: str = "") -> str:
        folder = self._config.default_capture_folder or ""
        return storage.timestamped_name(folder, title) if folder else ""


__all__ = ["WorkspaceBridgeService"]
