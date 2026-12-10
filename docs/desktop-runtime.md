# Desktop runtime controls

Spiritus owns the PyWebView shell and the local UI server. Applications can
configure the shell declaratively while keeping their bridge and UI
application-specific:

```python
from pathlib import Path

from spiritus import AppConfig, WebViewConfig, WindowConfig, run

run(AppConfig(
    app_id="my-app",
    app_title="My App",
    app_root=Path(__file__).resolve().parent,
    window=WindowConfig(
        width=1280,
        height=820,
        min_size=(960, 640),
        resizable=True,
    ),
    webview=WebViewConfig(
        debug=False,
        user_agent="MyApp/1.0",
    ),
))
```

The older `window_size` and `min_size` fields remain supported. If both the
legacy fields and `window` are supplied, `window` is authoritative.

The base `Bridge` exposes a `window` controller after startup. A custom bridge
that inherits from it can use methods such as `show`, `hide`, `minimize`,
`restore`, `resize`, `move`, `set_title`, `toggle_fullscreen`, `load_url`, and
`evaluate_js` without depending on PyWebView's raw window object.

Spiritus also coordinates the OpenCode process, tool server, and UI HTTP server
through one idempotent shutdown path. This keeps close-event, `finally`, and
`atexit` cleanup from racing or repeating, and applies the same hidden-console
policy to Windows engine teardown that is used at engine startup.

## Use the desktop shell without OpenCode

For an application that already serves its UI and API on localhost, use
`AppConfig(engine=None, ui_url=...)`. For example, once your FastAPI server
is listening, open the same dashboard URL you use in a browser.

```python
from pathlib import Path

from spiritus import AppConfig, run

run(AppConfig(
    app_id="my-dashboard",
    app_title="My Dashboard",
    app_root=Path(__file__).resolve().parent,
    engine=None,
    ui_url="http://127.0.0.1:8765/dashboard",
))
```

The URL can use HTTP or HTTPS on `localhost`, `127.0.0.1`, or `[::1]`.
The application owns the server and its provider calls. Start the server
before calling `run()` and stop it when the call returns or raises.
The page uses its own HTTP API. Spiritus opens the URL directly without
injecting a Python bridge or starting a second server.

For static assets, supply `ui_dir` instead of `ui_url`. Spiritus serves that
directory and shuts down its HTTP server when the window closes. You can
provide an optional `bridge_cls` that accepts `(config, None)` or
`(config, None, diagnostics)` for Python calls from the static UI.

For bundles using this entrypoint, omit OpenCode from the bundle's binary
and runtime-resource declarations. Declare your own application assets and
dependencies as usual.
