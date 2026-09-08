"""Provider-neutral inference contracts."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class ModelDescriptor:
    """A model exposed by an inference provider."""

    provider_id: str
    model_id: str
    label: str = ""
    capabilities: frozenset[str] = field(default_factory=frozenset)
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class AuthState:
    """Provider authentication state without exposing credential material."""

    provider_id: str
    status: str = "unknown"
    account: str | None = None
    message: str = ""


@dataclass(frozen=True, slots=True)
class ModelSelectionPolicy:
    """Application-controlled model/provider filtering preferences."""

    preferred_provider: str | None = None
    preferred_model: str | None = None
    allowed_providers: frozenset[str] = field(default_factory=frozenset)
    allowed_models: frozenset[str] = field(default_factory=frozenset)


@runtime_checkable
class InferenceProvider(Protocol):
    """Harness-independent inference provider contract."""

    @property
    def provider_id(self) -> str: ...

    def models(self) -> Iterable[ModelDescriptor]: ...

    def auth_state(self) -> AuthState: ...

    def select(self, policy: ModelSelectionPolicy) -> ModelDescriptor: ...


__all__ = [
    "AuthState",
    "InferenceProvider",
    "ModelDescriptor",
    "ModelSelectionPolicy",
]
