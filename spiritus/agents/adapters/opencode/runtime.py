"""OpenCode implementation of the Spiritus agent runtime adapter."""
from __future__ import annotations

import copy
import json
import os
import tempfile
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from ...api.agent import Agent
from ...api.events import SpiritusEvent
from ...api.runtime import (
    Message,
    RuntimeCapabilities,
    SessionInfo,
)
from .agent import agent_config
from .client import OpenCodeClient
from .commands import command_config
from .events import EventNormalizer
from .mcp import mcp_config
from .server import OpenCodeServer
from .skills import compile_skill
from .tools import ToolServer, compile_tool, tool_name
from .workspace import workspace_policy


def _deep_merge(base: dict, override: Mapping[str, Any]) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(result.get(key), dict) and isinstance(value, Mapping):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _agent_configuration(app: Any, agent: Agent) -> dict:
    tools: dict[str, bool] = {}
    permissions: dict[str, Any] = {}
    declared_tools = {tool.name: tool for tool in app.tools}
    resolved_tools: list[str] = []
    for name in agent.tools:
        definition = declared_tools.get(name)
        if definition is None:
            resolved_tools.append(name)
            continue
        resolved_name = tool_name(definition)
        resolved_tools.append(resolved_name)
        permissions[resolved_name] = definition.access.value
    if agent.delegates:
        tools["task"] = True
        permissions["task"] = {"*": "deny", **dict.fromkeys(agent.delegates, "allow")}
    declared_skills = {skill.name: skill for skill in app.skills}
    if agent.skills:
        tools["skill"] = True
        permissions["skill"] = {
            "*": "deny",
            **{name: declared_skills[name].access.value for name in agent.skills},
        }
    selected_mcp = set(agent.mcp_servers)
    for server in app.mcp_servers:
        enabled = server.name in selected_mcp and server.enabled
        tools[server.tool_pattern] = enabled
        permissions[server.tool_pattern] = server.access.value if enabled else "deny"
    if app.workspace is not None:
        workspace_tools, workspace_permissions = workspace_policy(
            app.workspace,
            app.project_root,
            agent.workspace_access,
        )
        tools.update(workspace_tools)
        permissions.update(workspace_permissions)
    return agent_config(
        agent,
        resolved_tools=tuple(resolved_tools),
        tool_overrides=tools,
        permission_overrides=permissions,
    )


def opencode_configuration(app: Any) -> dict:
    """Compile Spiritus declarations into OpenCode's configuration shape."""
    default = next(agent for agent in app.agents if agent.name == app.default_agent)
    generated = {
        "$schema": "https://opencode.ai/config.json",
        "model": str(default.model),
        "agent": {
            agent.name: _agent_configuration(app, agent)
            for agent in app.agents
        },
    }
    if app.commands:
        generated["command"] = {
            command.name: command_config(command) for command in app.commands
        }
    if app.mcp_servers:
        generated["mcp"] = {
            server.name: mcp_config(server) for server in app.mcp_servers
        }
    return _deep_merge(generated, app.raw_config)


def compile_app(app: Any) -> Path:
    """Materialize an application definition for the OpenCode adapter."""
    root = app.project_root
    root.mkdir(parents=True, exist_ok=True)
    app.engine_directory.mkdir(parents=True, exist_ok=True)
    if app.workspace is not None:
        app.workspace.ensure(root)
    for tool in app.tools:
        compile_tool(tool, root)
    for skill in app.skills:
        compile_skill(skill, root)
    target = root / "opencode.json"
    payload = json.dumps(opencode_configuration(app), indent=2) + "\n"
    fd, temporary = tempfile.mkstemp(prefix=".opencode-", suffix=".tmp", dir=root)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
        os.replace(temporary, target)
    except BaseException:
        try:
            Path(temporary).unlink()
        except OSError:
            pass
        raise
    return target


class OpenCodeRuntimeAdapter:
    """Translate Spiritus runtime operations to the pinned OpenCode API."""

    capabilities = RuntimeCapabilities(
        prompt=True,
        steer=False,
        abort=True,
        event_stream=True,
        structured_output=True,
        commands=True,
        approvals=True,
        native=frozenset({"mcp", "lsp", "vcs", "diffs", "revert"}),
    )

    def __init__(
        self,
        app: Any | None = None,
        *,
        client: OpenCodeClient | Any | None = None,
        server: OpenCodeServer | None = None,
        tool_server: ToolServer | None = None,
    ):
        self.app = app
        self.server = server or (
            OpenCodeServer(app.project_root) if app is not None else None
        )
        self.client = client
        self.tool_server = tool_server or (
            ToolServer(app.tools) if app is not None and app.tools else None
        )

    @property
    def request_timeout(self) -> float:
        return float(getattr(self.client, "request_timeout", 30))

    @property
    def desktop_backend(self) -> Any:
        """Return the OpenCode implementation of Spiritus' desktop backend."""
        if self.app is None or self.server is None:
            raise RuntimeError("OpenCode adapter has no desktop application")
        from .bridge import OpenCodeBridgeAdapter

        return OpenCodeBridgeAdapter(
            self.server,
            self.app.project_root,
            engine_directory=self.app.engine_directory,
        )

    def prepare(self) -> Path:
        if self.app is None:
            raise RuntimeError("OpenCode adapter has no application definition")
        return compile_app(self.app)

    def start(self) -> None:
        if self.client is not None:
            return
        if self.app is None or self.server is None:
            raise RuntimeError("OpenCode adapter has no application server")
        self.prepare()
        try:
            if self.tool_server is not None:
                self.server.set_environment(self.tool_server.start())
            port = self.server.start()
            client = OpenCodeClient(port, directory=self.app.engine_directory)
            self._preflight(client)
            self.client = client
        except BaseException:
            self.server.stop()
            if self.tool_server is not None:
                self.tool_server.stop()
            raise

    def _require_client(self) -> Any:
        if self.client is None:
            raise RuntimeError("OpenCode runtime adapter has not been started")
        return self.client

    def _preflight(self, client: OpenCodeClient) -> None:
        if self.app is None:
            return
        live_agents = {item["name"]: item for item in client.agents()}
        providers = client.providers()
        provider_map = {item["id"]: item for item in providers.get("all", [])}
        for agent in self.app.agents:
            try:
                loaded = live_agents[agent.name]
            except KeyError as exc:
                raise RuntimeError(f"OpenCode did not load agent {agent.name!r}") from exc
            if loaded.get("model") != agent.model.as_request():
                raise RuntimeError(
                    f"OpenCode resolved {agent.name!r} to {loaded.get('model')!r}, "
                    f"expected {agent.model.as_request()!r}"
                )
            provider = provider_map.get(agent.model.provider_id)
            if provider is None:
                raise RuntimeError(f"provider {agent.model.provider_id!r} is unavailable")
            models = provider.get("models", {})
            model_ids = (
                set(models)
                if isinstance(models, dict)
                else {item["id"] for item in models}
            )
            if agent.model.model_id not in model_ids:
                raise RuntimeError(f"model {str(agent.model)!r} is unavailable")
        if self.app.tools:
            available_tools = set(client.tool_ids())
            missing = {
                tool_name(tool)
                for tool in self.app.tools
                if tool_name(tool) not in available_tools
            }
            if missing:
                raise RuntimeError(f"OpenCode did not load tools {sorted(missing)!r}")
        if self.app.commands:
            loaded_commands = {item["name"] for item in client.commands()}
            missing_commands = {
                command.name
                for command in self.app.commands
                if command.name not in loaded_commands
            }
            if missing_commands:
                raise RuntimeError(
                    f"OpenCode did not load commands {sorted(missing_commands)!r}"
                )
        if self.app.mcp_servers:
            statuses = client.mcp_status()
            failed = {
                server.name: statuses.get(server.name)
                for server in self.app.mcp_servers
                if server.enabled
                and statuses.get(server.name, {}).get("status") != "connected"
            }
            if failed:
                raise RuntimeError(f"OpenCode MCP preflight failed: {failed!r}")

    def stop(self) -> None:
        if self.server is not None:
            self.server.stop()
        if self.tool_server is not None:
            self.tool_server.stop()
        self.client = None

    @staticmethod
    def _message(payload: Mapping[str, Any]) -> Message:
        info = payload.get("info", payload)
        raw_model = info.get("model") or {
            "providerID": info.get("providerID"),
            "modelID": info.get("modelID"),
        }
        model = None
        if raw_model.get("providerID") and raw_model.get("modelID"):
            from ...api.models import Model

            model = Model(raw_model["providerID"], raw_model["modelID"])
        return Message(
            id=info.get("id", ""),
            session_id=info.get("sessionID", ""),
            role=info.get("role", ""),
            parts=tuple(payload.get("parts", [])),
            agent=info.get("agent", ""),
            model=model,
            structured=info.get("structured"),
            error=info.get("error"),
            parent_id=info.get("parentID", ""),
        )

    @staticmethod
    def _session(payload: Mapping[str, Any]) -> SessionInfo:
        return SessionInfo(
            id=payload["id"],
            title=payload.get("title", ""),
            parent_id=payload.get("parentID"),
        )

    def create_session(self, body: dict) -> SessionInfo:
        return self._session(self._require_client().create_session(body))

    def session(self, session_id: str) -> SessionInfo:
        return self._session(self._require_client().session(session_id))

    def sessions(self) -> list[SessionInfo]:
        return [self._session(item) for item in self._require_client().sessions()]

    def delete_session(self, session_id: str) -> Any:
        return self._require_client().delete_session(session_id)

    def children(self, session_id: str) -> list[SessionInfo]:
        return [
            self._session(item)
            for item in self._require_client().children(session_id)
        ]

    def abort(self, session_id: str) -> bool:
        return self._require_client().abort(session_id)

    def messages(self, session_id: str) -> list[Message]:
        return [self._message(item) for item in self._require_client().messages(session_id)]

    def prompt(self, session_id: str, body: dict) -> Message:
        return self._message(self._require_client().prompt(session_id, body))

    def prompt_async(self, session_id: str, body: dict) -> None:
        self._require_client().prompt_async(session_id, body)

    def command(self, session_id: str, body: dict) -> Message:
        return self._message(self._require_client().command(session_id, body))

    def reply_permission(
        self,
        request_id: str,
        decision: str,
        *,
        message: str | None = None,
    ) -> None:
        self._require_client().reply_permission(request_id, decision, message=message)

    def events(
        self,
        session_id: str,
        *,
        ready=None,
        stop=None,
    ) -> Iterator[SpiritusEvent]:
        normalizer = EventNormalizer(session_id)
        for envelope in self._require_client().events(ready=ready, stop=stop):
            yield from normalizer.feed(envelope)


__all__ = [
    "OpenCodeRuntimeAdapter",
    "compile_app",
    "opencode_configuration",
]
