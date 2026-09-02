# Spiritus architecture migration

Spiritus is being destructively reorganized around four product domains:

```text
spiritus/
├── agents/
├── distribution/
├── shared/
└── ui/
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

## Remaining internal splits

The top-level ownership migration is complete. These files still contain more
than one internal layer and should be split smallest-first without adding new
semantics:

1. `agents/api/tools.py`: public `Tool`/`ToolContext` versus the OpenCode tool
   compiler and loopback tool host.
2. `agents/api/events.py`: public event values versus event normalization.
3. `ui/api/app.py`: public application declaration versus runtime composition.
4. `agents/core/sessions.py`: public session/run values, coordination, and
   OpenCode translation.
5. `ui/core/bridge.py`: UI transport versus agent/provider/application services.
6. `distribution/bundling.py`, `distribution/config.py`, and
   `distribution/updates.py`: API, core policy, and concrete implementation
   modules within the already-correct distribution domain.

