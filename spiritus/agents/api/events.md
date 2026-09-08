# Spiritus Agent Events

Spiritus exposes harness-neutral runtime events to the session and UI layers.
An adapter translates its native stream into these stable signals before core
orchestration sees them.

The current OpenCode adapter reads its SSE stream and emits generic runtime
signals:

- `message.updated` — message lifecycle and completion
- `message.part.updated` / `message.part.delta` — streaming content
- `session.status` / `session.idle` — busy and idle working state
- `session.updated` / `session.deleted` — session list changes
- `session.error` — runtime errors

None of these carry application-domain meaning. Core orchestration records and
normalizes them, while the UI turns them into view state without knowing what
the application *is*.
