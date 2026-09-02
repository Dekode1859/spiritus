"""Public agent contracts and compatibility access to OpenCode metadata."""

from .adapters.opencode.config import default_model, load_agents
from .api.agent import Agent

__all__ = ["Agent", "default_model", "load_agents"]
