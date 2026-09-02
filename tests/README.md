# Tests

The test suite covers Spiritus's public runtime and SDK boundaries: configuration,
storage, paths, agents, providers, engine provisioning, process lifecycle, the
runtime HTTP API, and the JavaScript-to-Python bridge.

## Run everything

```bash
uv run pytest
```

## Run individually

```bash
uv run pytest tests/test_bridge.py -v
uv run pytest tests/test_spiritus_contract.py -v
uv run ruff check .
uv build
```

## Refactor baseline

Architecture moves use branch coverage so a green suite is not mistaken for
complete behavioral reach:

```bash
uv run --with coverage coverage run --branch --source=spiritus -m pytest
uv run --with coverage coverage report -m
```

The baseline recorded before the domain restructure was 310 passed, 17 skipped,
and 74% branch coverage. After the first structural batch it is 328 passed,
17 skipped, and 75% branch coverage. The skipped tests are model-backed OpenCode
parity tests or pinned-engine contract tests and require their documented
environment flags.

For every structural batch, run the full offline suite before and after the
change, followed by Ruff and `uv build`. `test_architecture_imports.py` enforces
the four-domain tree and verifies that canonical modules import successfully;
legacy module paths are intentionally unsupported.

`test_bridge.py` requires an environment where `pywebview` can import. The
remaining runtime tests are designed to run headlessly.
