"""Compatibility location for the shared subprocess window policy."""
import os
import subprocess

from ....shared.subproc import hidden_console_kwargs

__all__ = ["hidden_console_kwargs", "os", "subprocess"]
