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
| `spiritus.persistence` | `spiritus.agents.core.persistence` |
| `spiritus.tracing` | `spiritus.agents.core.tracing` |
| `spiritus.dev` | `spiritus.agents.core.dev` |
| `spiritus.engine` | `spiritus.agents.adapters.opencode.engine` |
| `spiritus.providers` | `spiritus.agents.adapters.opencode.providers` |
| `spiritus.runtime.client` | `spiritus.agents.adapters.opencode.client` |
| `spiritus.runtime.server` | `spiritus.agents.adapters.opencode.server` |
| `spiritus.mcp` | `spiritus.agents.integrations.mcp` |
| `spiritus.integrations.browser_agent` | `spiritus.agents.integrations.browser` |
| `spiritus.bundling` | `spiritus.distribution.bundling` |
| `spiritus.bundle_config` | `spiritus.distribution.config` |
| `spiritus.updates` | `spiritus.distribution.updates` |

The documented package-root convenience imports such as `from spiritus import
App, Agent, Tool` remain available. Concrete implementation modules such as the
OpenCode engine are intentionally not re-exported from the package root.
