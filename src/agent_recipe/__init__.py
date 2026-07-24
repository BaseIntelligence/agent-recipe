"""agent-recipe: miner entry for agent-challenge (baseagent template + Phala path)."""

from __future__ import annotations

__version__ = "0.1.0"

# Product pins (documentation + CLI surface; not secrets).
DEFAULT_OPENROUTER_MODEL = "x-ai/grok-4.5"
UPSTREAM_BASEAGENT = "https://github.com/BaseIntelligence/baseagent"
AGENT_CHALLENGE_REPO = "https://github.com/BaseIntelligence/agent-challenge"
SELFDEPLOY_MODULE = "agent_challenge.selfdeploy"
PRISM_RECIPE_TWIN = "https://github.com/BaseIntelligence/prism-recipe"

__all__ = [
    "DEFAULT_OPENROUTER_MODEL",
    "UPSTREAM_BASEAGENT",
    "AGENT_CHALLENGE_REPO",
    "SELFDEPLOY_MODULE",
    "PRISM_RECIPE_TWIN",
    "__version__",
]
