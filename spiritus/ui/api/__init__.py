"""Public desktop application and window contracts."""

from .bridge import BridgeEndpoint, BridgeError
from .config import AppConfig, WebViewConfig, WindowConfig
from .runtime import (
    DEFAULT_APPLICATION_CAPABILITIES,
    ApplicationCapabilities,
    ApplicationRuntime,
    ApplicationSurface,
)
from .window import Window, WindowState

__all__ = [
    "AppConfig",
    "ApplicationCapabilities",
    "ApplicationRuntime",
    "ApplicationSurface",
    "BridgeEndpoint",
    "BridgeError",
    "DEFAULT_APPLICATION_CAPABILITIES",
    "WebViewConfig",
    "Window",
    "WindowConfig",
    "WindowState",
]
