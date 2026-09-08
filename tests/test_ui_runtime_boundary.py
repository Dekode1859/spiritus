from __future__ import annotations

from types import SimpleNamespace

from spiritus.ui.api.bridge import BridgeError
from spiritus.ui.api.runtime import (
    DEFAULT_APPLICATION_CAPABILITIES,
    ApplicationCapabilities,
)
from spiritus.ui.core.runtime import ApplicationRuntime


class FakeSurface:
    capabilities = ApplicationCapabilities(native=frozenset({"test"}))

    def __init__(self):
        self.window = SimpleNamespace()
        self.ran = False
        self.stopped = False

    def run(self):
        self.ran = True

    def stop(self):
        self.stopped = True


def test_application_runtime_composes_surface_and_bridge_without_agent_details():
    surface = FakeSurface()
    bridge = object()
    runtime = ApplicationRuntime(surface, bridge)

    runtime.run()
    runtime.stop()

    assert runtime.bridge is bridge
    assert runtime.window is surface.window
    assert runtime.capabilities.native == frozenset({"test"})
    assert surface.ran is True
    assert surface.stopped is True


def test_default_application_capabilities_are_serializable():
    payload = DEFAULT_APPLICATION_CAPABILITIES.to_payload()

    assert payload["window"] is True
    assert payload["bridge"] is True
    assert "javascript" in payload["native"]


def test_bridge_errors_have_stable_transport_payloads():
    error = BridgeError(
        "Permission denied",
        code="permission_denied",
        status=403,
        details={"capability": "clipboard"},
    )

    assert error.to_payload() == {
        "ok": False,
        "error": "Permission denied",
        "error_code": "permission_denied",
        "details": {"capability": "clipboard"},
    }
