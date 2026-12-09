"""AuraRetail Part 5 — Google ADK Multi-Agent Command Center package.

Exports `root_agent` so both `adk web` / `adk run` and the unified Executive
Command Center share the exact same multi-agent hierarchy.
"""

from .agent import root_agent

__all__ = ["root_agent"]
