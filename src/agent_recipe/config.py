"""Product pins and path helpers for agent-recipe."""

from __future__ import annotations

from pathlib import Path

# Measured / documented OpenRouter model pin for agent-challenge review narrative.
DEFAULT_OPENROUTER_MODEL = "x-ai/grok-4.5"

UPSTREAM_BASEAGENT_URL = "https://github.com/BaseIntelligence/baseagent"
AGENT_CHALLENGE_URL = "https://github.com/BaseIntelligence/agent-challenge"
SELFDEPLOY_MODULE = "agent_challenge.selfdeploy"
SELFDEPLOY_HELP_CMD = ("python", "-m", "agent_challenge.selfdeploy", "--help")

# Base public coordination (not a secret).
DEFAULT_BASE_API_URL = "https://chain.joinbase.ai"

# Money / safety defaults mirrored from agent-challenge self-deploy docs.
DEFAULT_MONEY_CAP_USD = 20.0
DEFAULT_REVIEW_INSTANCE = "tdx.small"
DEFAULT_EVAL_INSTANCE = "tdx.small"

# Lineage note: baseagent remains the upstream template; this repo is the
# miner product entry (prism-recipe twin). Do not rename baseagent here.
TEMPLATE_REL = Path("template") / "baseagent"
TEMPLATE_AGENT_PY = TEMPLATE_REL / "agent.py"
TEMPLATE_UPSTREAM_COMMIT = TEMPLATE_REL / "UPSTREAM_COMMIT.txt"


def repo_root() -> Path:
    """Return checkout root (parent of ``src/``)."""
    return Path(__file__).resolve().parents[2]


def template_agent_path() -> Path:
    return repo_root() / TEMPLATE_AGENT_PY


def template_upstream_commit() -> str | None:
    path = repo_root() / TEMPLATE_UPSTREAM_COMMIT
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip()
    return text or None
