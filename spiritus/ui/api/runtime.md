# Desktop Application Runtime

The `ui/` domain is the Spiritus desktop/application runtime. It is separate
from the agent runtime:

```text
ApplicationRuntime
  ├── Window + native capabilities
  ├── UI bridge transport and events
  └── frontend surface (PyWebView today)
          └── agent backend supplied by the selected agent runtime
```

`ui/api` contains platform-neutral contracts. `ui/core` composes lifecycle and
the local request/response/event transport without importing PyWebView.
`ui/webview` implements the current HTML/CSS/JavaScript surface and maps the
window contract to PyWebView. Future frontend implementations should use the
same `ApplicationRuntime` surface rather than introducing alternate bridge
semantics.

`Bridge` is the endpoint composition facade. It owns application configuration,
capability discovery, and window attachment while delegating agent/session,
workspace, and PyWebView-native operations to separate services. The frontend
may still receive one JavaScript API object, but the implementation is no
longer a single service. Applications migrating custom integrations should use
the canonical service paths in `migration/module-paths.md`; former internal
implementation paths are not compatibility APIs.
