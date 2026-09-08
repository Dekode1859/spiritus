# Spiritus Agent Runtime

The public runtime vocabulary is harness-neutral:

- `Runtime` owns application lifecycle and exposes `RuntimeCapabilities`.
- `Runtime.desktop_backend` supplies the UI-facing backend for the selected
  runtime adapter without exposing its native server or transport.
- `Session` is a conversation handle managed by Spiritus core.
- `Agent`, `Tool`, `Skill`, `PermissionPolicy`, and `ContextPolicy` describe
  application intent.
- `Message` and `SpiritusEvent` values are normalized before they reach core
  orchestration or the UI.
- `InferenceProvider`, `ModelDescriptor`, `AuthState`, and
  `ModelSelectionPolicy` describe model selection independently of a runtime
  harness.

`RuntimeAdapter` is the replaceable boundary consumed by
`spiritus.agents.core`. It owns process lifecycle, native HTTP/RPC calls,
native event decoding, configuration compilation, and harness-specific tool
hosting. The current implementation is
`spiritus.agents.adapters.opencode.runtime.OpenCodeRuntimeAdapter`.
Its `desktop_backend` is the only backend handed to the generic desktop bridge;
the shell does not inspect the OpenCode server directly.

Applications should obtain the registered runtime through `App.runtime()` and
should not import OpenCode transport or event modules directly. A future Pi
adapter can implement the same boundary without changing session persistence,
run diagnostics, or the public application vocabulary.
