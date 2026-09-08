"""High-level application definition and runtime composition."""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...agents.api.agent import Agent
from ...agents.api.commands import Command
from ...agents.api.skills import Skill
from ...agents.api.tools import Tool
from ...agents.api.workspace import Workspace
from ...agents.core.runtime import (
    create_runtime,
    default_runtime_configuration,
    prepare_default_runtime,
)
from ...agents.core.tracing import DiagnosticPolicy
from ...agents.integrations.mcp import MCPServer
from ..core import paths
from .config import AppConfig, WebViewConfig, WindowConfig

if TYPE_CHECKING:
    from ...agents.core.runtime import AgentRuntime

_APP_ID = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


@dataclass(slots=True)
class App:
    """A declarative Spiritus application.

    ``raw_config`` is an explicit advanced escape hatch applied after generated
    values. It is never populated implicitly from a developer's global config.
    """

    id: str
    title: str
    root: Path
    agents: tuple[Agent, ...]
    default_agent: str = ""
    workspace: Workspace | None = None
    tools: tuple[Tool, ...] = field(default_factory=tuple)
    skills: tuple[Skill, ...] = field(default_factory=tuple)
    commands: tuple[Command, ...] = field(default_factory=tuple)
    mcp_servers: tuple[MCPServer, ...] = field(default_factory=tuple)
    diagnostic_policy: DiagnosticPolicy = field(default_factory=DiagnosticPolicy)
    raw_config: Mapping[str, Any] = field(default_factory=dict)
    ui_dir: Path | None = None
    bridge_cls: type[Any] | None = None
    default_capture_folder: str = ""
    window: WindowConfig | None = None
    webview: WebViewConfig | None = None

    def __post_init__(self) -> None:
        self.id = self.id.strip()
        if not _APP_ID.fullmatch(self.id):
            raise ValueError(
                "app id must start with a lowercase letter or digit and contain only "
                "lowercase letters, digits, '.', '_' or '-'"
            )
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("app title cannot be empty")
        self.root = Path(self.root)
        self.agents = tuple(self.agents)
        if not self.agents:
            raise ValueError("an app must declare at least one agent")
        names = [agent.name for agent in self.agents]
        if len(names) != len(set(names)):
            raise ValueError("agent names must be unique within an app")
        by_name = {agent.name: agent for agent in self.agents}
        for agent in self.agents:
            for delegate in agent.delegates:
                if delegate == agent.name:
                    raise ValueError(f"agent {agent.name!r} cannot delegate to itself")
                target = by_name.get(delegate)
                if target is None:
                    raise ValueError(
                        f"agent {agent.name!r} delegates to unknown agent {delegate!r}"
                    )
                if target.mode not in {"subagent", "all"}:
                    raise ValueError(
                        f"delegated agent {delegate!r} must use mode 'subagent' or 'all'"
                    )
        self._validate_delegation_graph(by_name)
        self.default_agent = self.default_agent.strip() or names[0]
        if self.default_agent not in names:
            raise ValueError(f"default agent {self.default_agent!r} is not declared")
        if self.workspace is not None and not isinstance(self.workspace, Workspace):
            raise TypeError("workspace must be a Workspace value")
        if self.workspace is None:
            for agent in self.agents:
                if agent.workspace_access:
                    raise ValueError(
                        f"agent {agent.name!r} declares workspace access but the app has "
                        "no workspace"
                    )
        else:
            known = set(self.workspace.folder_names)
            for agent in self.agents:
                unknown = {
                    grant.folder for grant in agent.workspace_access
                    if grant.folder not in known
                }
                if unknown:
                    raise ValueError(
                        f"agent {agent.name!r} references unknown workspace folders "
                        f"{sorted(unknown)!r}"
                    )
        self.tools = tuple(self.tools)
        if any(not isinstance(tool, Tool) for tool in self.tools):
            raise TypeError("tools must contain Tool values")
        tool_names = [tool.name for tool in self.tools]
        if len(tool_names) != len(set(tool_names)):
            raise ValueError("tool names must be unique within an app")
        self.skills = tuple(self.skills)
        self.commands = tuple(self.commands)
        self.mcp_servers = tuple(self.mcp_servers)
        self._validate_extensions(by_name)
        if not isinstance(self.raw_config, Mapping):
            raise TypeError("raw_config must be a mapping")
        if not isinstance(self.diagnostic_policy, DiagnosticPolicy):
            raise TypeError("diagnostic_policy must be a DiagnosticPolicy value")

    @property
    def project_root(self) -> Path:
        return paths.project_root(self.root, self.id)

    def apply_bundle_environment(self) -> None:
        """Apply identity and workspace overrides emitted by a bundle variant."""
        app_id = os.environ.get("SPIRITUS_APP_ID", "").strip()
        if app_id:
            if not _APP_ID.fullmatch(app_id):
                raise ValueError("SPIRITUS_APP_ID is not a valid application id")
            self.id = app_id
        title = os.environ.get("SPIRITUS_APP_TITLE", "").strip()
        if title:
            self.title = title
        workspace_dirname = os.environ.get("SPIRITUS_WORKSPACE_DIRNAME", "").strip()
        if workspace_dirname and self.workspace is not None:
            self.workspace = Workspace(self.workspace.folders, dirname=workspace_dirname)

    @property
    def engine_directory(self) -> Path:
        """Empty worktree used to keep app/config files outside agent scope."""
        return self.project_root / ".spiritus" / "worktree"

    @property
    def workspace_root(self) -> Path | None:
        return self.workspace.root(self.project_root) if self.workspace else None

    @staticmethod
    def _validate_delegation_graph(agents: Mapping[str, Agent]) -> None:
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(name: str) -> None:
            if name in visited:
                return
            if name in visiting:
                raise ValueError("agent delegation graph cannot contain a cycle")
            visiting.add(name)
            for child in agents[name].delegates:
                visit(child)
            visiting.remove(name)
            visited.add(name)

        for name in agents:
            visit(name)

    def _validate_extensions(self, agents: Mapping[str, Agent]) -> None:
        groups = (
            (self.skills, Skill, "skill"),
            (self.commands, Command, "command"),
            (self.mcp_servers, MCPServer, "MCP server"),
        )
        for values, expected_type, label in groups:
            if any(not isinstance(item, expected_type) for item in values):
                raise TypeError(f"{label}s must contain {expected_type.__name__} values")
            names = [item.name for item in values]
            if len(names) != len(set(names)):
                raise ValueError(f"{label} names must be unique within an app")

        skill_names = {skill.name for skill in self.skills}
        mcp_names = {server.name for server in self.mcp_servers}
        for agent in agents.values():
            missing_skills = set(agent.skills) - skill_names
            if missing_skills:
                raise ValueError(
                    f"agent {agent.name!r} references unknown skills "
                    f"{sorted(missing_skills)!r}"
                )
            missing_mcp = set(agent.mcp_servers) - mcp_names
            if missing_mcp:
                raise ValueError(
                    f"agent {agent.name!r} references unknown MCP servers "
                    f"{sorted(missing_mcp)!r}"
                )
        for command in self.commands:
            if command.agent and command.agent not in agents:
                raise ValueError(
                    f"command {command.name!r} references unknown agent "
                    f"{command.agent!r}"
                )

    def opencode_config(self) -> dict:
        """Return the registered adapter's native configuration.

        This compatibility method remains for existing OpenCode applications;
        the configuration compiler itself belongs to the adapter.
        """
        return default_runtime_configuration(self)

    def compile(self) -> Path:
        """Prepare the application through the registered runtime adapter."""
        return prepare_default_runtime(self)

    def runtime(self) -> AgentRuntime:
        return create_runtime(self)

    def to_config(self) -> AppConfig:
        """Adapt the high-level definition to the existing desktop shell."""
        return AppConfig(
            app_id=self.id,
            app_title=self.title,
            app_root=self.root,
            default_agent=self.default_agent,
            engine_directory=self.engine_directory,
            workspace_dirname=self.workspace.dirname if self.workspace else "workspace",
            workspace_folders=self.workspace.folders if self.workspace else (),
            diagnostic_policy=self.diagnostic_policy,
            ui_dir=self.ui_dir,
            bridge_cls=self.bridge_cls,
            default_capture_folder=self.default_capture_folder,
            window=self.window,
            webview=self.webview,
        )

    def run(self) -> None:
        """Compile and launch the existing desktop shell for this app."""
        from ..webview.shell import run

        run(self)


__all__ = ["App"]
