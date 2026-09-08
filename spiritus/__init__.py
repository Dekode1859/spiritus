"""Spiritus — an SDK and runtime for agent-powered applications.

The package provides the runtime foundation and public abstractions that let an
application use OpenCode agents, tools, skills, permissions, and integrations
without implementing the underlying process and communication plumbing.

Public API:

    from spiritus import Agent, App, AppConfig, WorkspaceFolder, run

    run(AppConfig(
        app_id="my-app",
        app_title="My App",
        app_root=Path(__file__).parent,
        workspace_folders=(WorkspaceFolder("inbox", "inbox"), ...),
    ))

"""
from .agents.adapters.opencode.agent import agent_config
from .agents.adapters.opencode.runtime import (
    OpenCodeRuntimeAdapter,
    opencode_configuration,
)
from .agents.adapters.opencode.skills import compile_skill
from .agents.adapters.opencode.workspace import workspace_policy
from .agents.api.agent import Agent
from .agents.api.commands import Command
from .agents.api.events import (
    ApprovalRequested,
    ApprovalResolved,
    RunCompleted,
    RunEvent,
    RunFailed,
    RunIdle,
    RunStarted,
    SpiritusEvent,
    TextDelta,
    TextSnapshot,
    ToolCompleted,
    ToolFailed,
    ToolProgress,
    ToolStarted,
)
from .agents.api.models import Model
from .agents.api.permissions import Access, ApprovalDecision
from .agents.api.providers import (
    AuthState,
    InferenceProvider,
    ModelDescriptor,
    ModelSelectionPolicy,
)
from .agents.api.runtime import (
    ContextPolicy,
    PermissionPolicy,
    Runtime,
    RuntimeAdapter,
    RuntimeAdapterError,
    RuntimeCapabilities,
    register_runtime_compilers,
)
from .agents.api.skills import Skill
from .agents.api.tools import Tool, ToolContext
from .agents.api.workspace import Workspace, WorkspaceAccess, WorkspaceFolder
from .agents.core.runtime import AgentRuntime, register_default_runtime
from .agents.core.sessions import (
    ApplicationRun,
    Message,
    OutputSchema,
    OutputValidationError,
    RunCancelledError,
    RunExecutionError,
    RunHandle,
    RunManager,
    RunResult,
    Session,
    SessionInfo,
    StructuredOutputError,
)
from .agents.core.tracing import (
    DiagnosticPolicy,
    Diagnostics,
    FailureKind,
    FailureLayer,
    RunFailure,
    RunRecord,
    RunStage,
    RunStatus,
    RunStore,
    StageStatus,
    TraceFilter,
    TraceKind,
    TraceRecord,
    TraceRenderer,
    TraceStore,
)
from .agents.integrations.mcp import MCPServer
from .distribution.bundling import (
    BundleError,
    BundleResource,
    BundleResult,
    BundleSpec,
    build_bundle,
    check_bundle,
    variant_spec,
)
from .distribution.updates import (
    GitHubReleaseSource,
    GitLabReleaseSource,
    InstallerHandoff,
    JsonFeedSource,
    ReleaseCandidate,
    ReleaseSource,
    SemVerPolicy,
    StagedUpdate,
    SubprocessInstallerHandoff,
    UpdateArtifact,
    UpdateCheck,
    UpdateClient,
    UpdateConfig,
    UpdateConfigurationError,
    UpdateDownloader,
    UpdateDownloadError,
    UpdateError,
    UpdateInstallerError,
    UpdateSourceError,
    UpdateStatus,
    UpdateVerificationError,
    VersionPolicy,
)
from .ui.api.app import App
from .ui.api.bridge import BridgeError
from .ui.api.config import AppConfig, WebViewConfig, WindowConfig
from .ui.api.runtime import ApplicationCapabilities, ApplicationRuntime
from .ui.api.window import Window, WindowState
from .ui.webview.shell import run

register_default_runtime(
    OpenCodeRuntimeAdapter,
    configuration=opencode_configuration,
)
register_runtime_compilers(
    agent=agent_config,
    skill=compile_skill,
    workspace_policy=workspace_policy,
)

__all__ = [
    "Access",
    "ApplicationRun",
    "ApplicationCapabilities",
    "ApplicationRuntime",
    "Agent",
    "AgentRuntime",
    "AuthState",
    "App",
    "AppConfig",
    "WebViewConfig",
    "Window",
    "WindowConfig",
    "WindowState",
    "BundleError",
    "BundleResource",
    "BundleResult",
    "BundleSpec",
    "BridgeError",
    "ApprovalDecision",
    "ApprovalRequested",
    "ApprovalResolved",
    "Command",
    "ContextPolicy",
    "DiagnosticPolicy",
    "Diagnostics",
    "Message",
    "MCPServer",
    "InferenceProvider",
    "Model",
    "ModelDescriptor",
    "ModelSelectionPolicy",
    "OutputSchema",
    "OutputValidationError",
    "RunCompleted",
    "RunCancelledError",
    "RunEvent",
    "RunExecutionError",
    "RunFailed",
    "RunHandle",
    "RunManager",
    "RunIdle",
    "RunResult",
    "RunStarted",
    "SpiritusEvent",
    "PermissionPolicy",
    "Runtime",
    "RuntimeAdapter",
    "RuntimeAdapterError",
    "RuntimeCapabilities",
    "Session",
    "SessionInfo",
    "Skill",
    "StructuredOutputError",
    "TextDelta",
    "TextSnapshot",
    "Tool",
    "ToolContext",
    "ToolCompleted",
    "ToolFailed",
    "ToolProgress",
    "ToolStarted",
    "FailureLayer",
    "FailureKind",
    "RunFailure",
    "RunRecord",
    "RunStatus",
    "RunStage",
    "RunStore",
    "StageStatus",
    "TraceFilter",
    "TraceKind",
    "TraceRecord",
    "TraceRenderer",
    "TraceStore",
    "WorkspaceFolder",
    "Workspace",
    "WorkspaceAccess",
    "GitLabReleaseSource",
    "GitHubReleaseSource",
    "InstallerHandoff",
    "JsonFeedSource",
    "ReleaseCandidate",
    "ReleaseSource",
    "SemVerPolicy",
    "UpdateArtifact",
    "UpdateCheck",
    "UpdateClient",
    "UpdateConfig",
    "UpdateDownloader",
    "UpdateConfigurationError",
    "UpdateDownloadError",
    "UpdateError",
    "UpdateInstallerError",
    "UpdateSourceError",
    "UpdateStatus",
    "UpdateVerificationError",
    "VersionPolicy",
    "StagedUpdate",
    "SubprocessInstallerHandoff",
    "build_bundle",
    "check_bundle",
    "variant_spec",
    "run",
]


def _read_version() -> str:
    """Report the version this package was installed from.

    `pyproject.toml` is the single source of truth; the version is not written
    down anywhere in the source. Reading it back from installed distribution
    metadata is what makes that true in both directions — an installed copy
    reports the version of the artifact it came from, never a number that a
    working tree has since moved past.

    The distribution name is spelled out rather than derived from `__name__` so
    the lookup remains explicit if the package layout changes later.
    """
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("spiritus")
    except PackageNotFoundError:
        pass

    # Not installed — a source tree on sys.path. Fall back to the pyproject.toml
    # beside the package, which is the same source of truth an install reads.
    import tomllib
    from pathlib import Path

    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    try:
        with pyproject.open("rb") as fh:
            return tomllib.load(fh)["project"]["version"]
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        # Neither installed nor beside its own source: nothing can be known.
        return "0.0.0"


__version__ = _read_version()
