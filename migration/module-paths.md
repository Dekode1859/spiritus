# Canonical module paths

The former flattened paths were removed rather than deprecated.

| Former path | Canonical path |
| --- | --- |
| `spiritus.app` | `spiritus.ui.api.app` |
| `spiritus.bridge` | `spiritus.ui.core.bridge` |
| `spiritus.config` | `spiritus.ui.api.config` |
| `spiritus.runtime.shell` | `spiritus.ui.webview.shell` |
| `spiritus.runtime.window` | `spiritus.ui.webview.window` |
| `spiritus.runtime.lifecycle` | `spiritus.ui.core.lifecycle` |
| `spiritus.runtime.paths` | `spiritus.ui.core.paths` |
| `spiritus.runtime.windows` | `spiritus.ui.platforms.windows.process` |
| `spiritus.runtime.subproc` | `spiritus.shared.subproc` |
| `spiritus.storage` | `spiritus.ui.core.filesystem` |
| `spiritus.agents.Agent` | `spiritus.agents.api.agent.Agent` |
| `spiritus.commands` | `spiritus.agents.api.commands` |
| `spiritus.models` | `spiritus.agents.api.models` |
| `spiritus.permissions` | `spiritus.agents.api.permissions` |
| `spiritus.skills` | `spiritus.agents.api.skills` |
| `spiritus.tools` | `spiritus.agents.api.tools` |
| `spiritus.events` | `spiritus.agents.api.events` |
| `spiritus.sessions` | `spiritus.agents.core.sessions` |
| `spiritus.agent_runtime` | `spiritus.agents.core.runtime` |
| `spiritus.persistence` | `spiritus.agents.core.persistence` |
| `spiritus.tracing` | `spiritus.agents.core.tracing` |
| `spiritus.dev` | `spiritus.agents.core.dev` |
| `spiritus.engine` | `spiritus.agents.adapters.opencode.engine` |
| `spiritus.providers` | `spiritus.agents.adapters.opencode.providers` |
| `spiritus.runtime.client` | `spiritus.agents.adapters.opencode.client` |
| `spiritus.runtime.server` | `spiritus.agents.adapters.opencode.server` |
| OpenCode desktop bridge backend | `spiritus.agents.adapters.opencode.bridge` |
| `spiritus.mcp` | `spiritus.agents.integrations.mcp` |
| `spiritus.integrations.browser_agent` | `spiritus.agents.integrations.browser` |
| `spiritus.bundling` | `spiritus.distribution.bundling` |
| `spiritus.bundle_config` | `spiritus.distribution.config` |
| `spiritus.updates` | `spiritus.distribution.updates` |
| former bridge agent/session implementation | `spiritus.ui.core.agent_bridge` |
| former bridge workspace/storage implementation | `spiritus.ui.core.workspace_bridge` |
| former bridge PyWebView/native implementation | `spiritus.ui.webview.native_bridge` |

OpenCode-specific operations were also removed from the public `Tool` value:

| Former API | Canonical API |
| --- | --- |
| `tool.engine_name` | `spiritus.agents.adapters.opencode.tools.tool_name(tool)` |
| `tool.compile(project_root)` | `spiritus.agents.adapters.opencode.tools.compile_tool(tool, project_root)` |
| `spiritus.agents.api.tools.ToolServer` | `spiritus.agents.adapters.opencode.tools.ToolServer` |
| `spiritus.agents.api.events.EventNormalizer` | `spiritus.agents.adapters.opencode.events.EventNormalizer` |
| `spiritus.ui.api.app.AgentRuntime` | `spiritus.agents.core.runtime.AgentRuntime` |

The Spiritus-owned runtime contracts live in `spiritus.agents.api.runtime` and
the lifecycle/session orchestration lives in `spiritus.agents.core.runtime`.
OpenCode transport, event normalization, configuration compilation, and tool
hosting live under `spiritus.agents.adapters.opencode`. Applications should
depend on the Spiritus contracts; the adapter is selected by the package
composition root.

The desktop application boundary is split similarly:

| Responsibility | Canonical path |
| --- | --- |
| application/window/runtime contracts | `spiritus.ui.api.runtime`, `spiritus.ui.api.window` |
| structured bridge errors | `spiritus.ui.api.bridge` |
| bridge endpoint composition | `spiritus.ui.core.bridge` |
| agent/session/provider bridge service | `spiritus.ui.core.agent_bridge` |
| workspace bridge service | `spiritus.ui.core.workspace_bridge` |
| application runtime composition | `spiritus.ui.core.runtime` |
| framework-neutral HTTP/SSE bridge transport | `spiritus.ui.core.transport` |
| PyWebView application surface | `spiritus.ui.webview.application` |
| PyWebView window implementation | `spiritus.ui.webview.window` |
| PyWebView/native bridge service | `spiritus.ui.webview.native_bridge` |

The agent runtime is composed beside the desktop runtime. An agent adapter may
provide the backend consumed by the bridge, but it does not own the window,
frontend rendering surface, local UI server, or desktop capability contract.

The documented package-root convenience imports such as `from spiritus import
App, Agent, Tool` remain available. Concrete implementation modules such as the
OpenCode engine are intentionally not re-exported from the package root.
