# Spiritus Agent Tools

Tools are **stateless, composable, and generic**. Spiritus owns the declaration
and invocation contract; a runtime adapter owns registration and transport into
its harness.

The OpenCode adapter currently maps the contract to the harness primitives:

| Capability | Provided by OpenCode as |
|---------------------------|-------------------------|
| `fetch_file` | `read` |
| `write_file` | `write` / `edit` |
| `http_request` | `webfetch` |
| `parse_json` | available via `bash` |

Spiritus can add higher-level tool abstractions where they reduce application
complexity without making the public contract depend on one harness's
permission model or execution pipeline.

## Application-level tools

Application-specific tools belong in the consuming application or in an MCP
server declared by it. They do not belong in the reusable Spiritus package.
