"""Public agent contracts and adapter-independent package exports."""

from .adapters.opencode.config import default_model, load_agents
from .api.agent import Agent

__all__ = ["Agent", "default_model", "load_agents"]
