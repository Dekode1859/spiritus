"""Tests for the Spiritus-owned runtime boundary."""
from __future__ import annotations

import asyncio

from spiritus import Agent, AgentRuntime, App, RuntimeCapabilities
from spiritus.agents.adapters.opencode.bridge import OpenCodeBridgeAdapter
from spiritus.agents.adapters.opencode.runtime import OpenCodeRuntimeAdapter
from spiritus.agents.api.runtime import RuntimeAdapterError


class FakeAdapter:
    capabilities = RuntimeCapabilities(
        prompt=True,
        event_stream=False,
        native=frozenset({"test"}),
    )

    def __init__(self):
        self.started = False
        self.stopped = False
        self.desktop_backend = object()

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True


def make_app(tmp_path):
    return App(
        "runtime-probe",
        "Runtime Probe",
        tmp_path,
        (
            Agent(
                "assistant",
                "Runtime probe agent",
                "Return a result.",
                "opencode/test-model",
            ),
        ),
    )


def test_spiritus_runtime_owns_lifecycle_and_session_composition(tmp_path):
    adapter = FakeAdapter()
    runtime = AgentRuntime(make_app(tmp_path), adapter)

    async def scenario():
        await runtime.start()
        assert runtime.started is True
        assert runtime.require_sessions()._adapter is adapter
        assert runtime.desktop_backend is adapter.desktop_backend
        await runtime.stop()

    asyncio.run(scenario())
    assert adapter.started is True
    assert adapter.stopped is True


def test_app_selects_the_registered_opencode_adapter_without_exposing_it_in_core(
    tmp_path,
):
    runtime = make_app(tmp_path).runtime()

    assert isinstance(runtime, AgentRuntime)
    assert isinstance(runtime.adapter, OpenCodeRuntimeAdapter)
    assert runtime.capabilities.structured_output is True
    assert "mcp" in runtime.capabilities.native


def test_runtime_supplies_the_adapter_owned_desktop_backend(tmp_path):
    runtime = make_app(tmp_path).runtime()

    backend = runtime.desktop_backend

    assert isinstance(backend, OpenCodeBridgeAdapter)
    assert backend.project_root == runtime.app.project_root


def test_adapter_errors_are_runtime_transport_errors():
    error = RuntimeAdapterError("connection failed", status=503, data={"retry": True})

    assert isinstance(error, RuntimeError)
    assert error.status == 503
    assert error.data == {"retry": True}
