# Spiritus architecture migration

Spiritus is being destructively reorganized around four product domains:

```text
spiritus/
|-- agents/
|-- distribution/
|-- shared/
`-- ui/
```

There is no compatibility layer for the former flattened package layout. Code,
tests, and applications must import the canonical modules listed in
`module-paths.md`. The package root retains only `__init__.py` for the supported
convenience API and `__main__.py` for the CLI entry point.

## Behavioral contract

The restructure changes ownership and import paths, not capability semantics.
The pre-migration baseline is the behavior at tag `v0.0.36`:

- 310 offline tests passed and 17 environment-dependent tests skipped;
- branch coverage was 74%;
- Ruff, source distribution, and wheel builds passed.

After every migration batch, run:

```bash
uv run pytest
uv run --with coverage coverage run --branch --source=spiritus -m pytest
uv run --with coverage coverage report -m
uv run ruff check .
uv build
```

Live OpenCode parity remains available through `SPIRITUS_RUN_ENGINE=1` and
`SPIRITUS_RUN_LIVE=1` where the environment provides the pinned engine and model
access.

## Enforcement

`tests/test_architecture_imports.py` fails when:

- a fifth top-level package directory appears under `spiritus/`;
- an implementation module is added beside the package entry points; or
- a required canonical domain module cannot be imported.

## Runtime boundary status

The first agent-runtime boundary is now implemented. `agents/api/runtime.py`
defines the neutral runtime vocabulary and adapter protocol, while
`agents/core/runtime.py` owns lifecycle composition, persistence, diagnostics,
and session orchestration. The OpenCode implementation is in
`agents/adapters/opencode/runtime.py`; its client, server, event normalizer,
configuration compilers, and tool host stay adapter-owned. The existing
desktop bridge now consumes an adapter-owned backend from the Spiritus runtime.
The declarative `App` path starts and stops through `AgentRuntime`; the older
`AppConfig` entry point remains available while applications migrate to the
higher-level SDK. It is not a promise that former internal modules or bridge
implementation details remain source-compatible.

The desktop runtime split is also now explicit: `ui/api` owns neutral window,
capability, bridge-error, and application-runtime contracts; `ui/core` owns
the application runtime composition, framework-neutral HTTP/SSE transport, and
service composition; `ui/webview` owns PyWebView rendering, window mapping,
and native application controls. `Bridge` is now only the endpoint composition
facade. Its agent, workspace, and PyWebView-native behavior is implemented by
separate services.

## Remaining internal splits

The top-level ownership migration is complete. These files still contain more
than one internal layer and should be split smallest-first without adding new
semantics:

1. `agents/core/sessions.py`: public session/run values and coordination can be
   split further into smaller Spiritus-owned units.
2. `distribution/bundling.py`, `distribution/config.py`, and
   `distribution/updates.py`: API, core policy, and concrete implementation
   modules within the already-correct distribution domain.

## Bridge service migration

Persona integration required App to carry ui_dir, bridge_cls,
default_capture_folder, window, and webview into desktop composition. These
are application options, separate from agent adapter configuration. Changing
the default model updates generated agents that used the previous default;
agents with independently selected models keep those selections.

The former bridge implementation combined endpoint composition, agent/session
operations, workspace storage, dialogs, browser automation, and PDF export in
one module. Those responsibilities now have explicit owners:

| Responsibility | New owner |
| --- | --- |
| endpoint composition and config/capability payloads | `spiritus.ui.core.bridge.Bridge` |
| agent/session/provider operations | `spiritus.ui.core.agent_bridge.AgentBridgeService` |
| application workspace CRUD | `spiritus.ui.core.workspace_bridge.WorkspaceBridgeService` |
| PyWebView dialogs, browser helpers, and PDF export | `spiritus.ui.webview.native_bridge.PyWebViewBridgeService` |
| HTTP/SSE/static transport | `spiritus.ui.core.transport` |

Applications with custom bridge composition should construct these services
explicitly and pass the selected native service only when the PyWebView
surface is in use. The bridge constructor receives `(config, backend,
diagnostics, native=...)`; `backend` is the selected agent adapter's desktop
backend, and `native` is the PyWebView service. Do not import removed
implementation details from the old bridge module; update the application to
the canonical paths above.
