"""Thin reference helpers for agent-challenge Phala self-deploy.

This package does **not** vendor agent-challenge. Miners install
``agent-challenge`` (or clone BaseIntelligence/agent-challenge) and run:

    python -m agent_challenge.selfdeploy <subcommand>

We only document, discover, and optionally shell out when the module is present.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from typing import Sequence

from agent_recipe.config import (
    DEFAULT_MONEY_CAP_USD,
    DEFAULT_OPENROUTER_MODEL,
    SELFDEPLOY_MODULE,
)


@dataclass(frozen=True)
class SelfDeployStatus:
    """Discovery result for Phala self-deploy availability on this host."""

    module: str
    importable: bool
    phala_key_present: bool
    openrouter_key_present: bool
    recommended_model: str
    money_cap_usd: float
    invoke: str
    note: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def _env_present(name: str) -> bool:
    value = os.environ.get(name)
    return bool(value and value.strip())


def selfdeploy_importable() -> bool:
    """Return True only when agent_challenge.selfdeploy can be resolved.

    ``find_spec`` raises ``ModuleNotFoundError`` when a parent package is
    missing (not importable), so treat that as False.
    """
    try:
        return importlib.util.find_spec(SELFDEPLOY_MODULE) is not None
    except ModuleNotFoundError:
        return False


def probe_selfdeploy() -> SelfDeployStatus:
    """Report whether selfdeploy + keys are available (never print key values)."""
    importable = selfdeploy_importable()
    phala = _env_present("PHALA_CLOUD_API_KEY")
    openrouter = _env_present("OPENROUTER_API_KEY")
    if not importable:
        note = (
            "Install agent-challenge to use live self-deploy: "
            "pip install -e <path-to-BaseIntelligence/agent-challenge> "
            "or clone https://github.com/BaseIntelligence/agent-challenge"
        )
    elif not phala:
        note = (
            "PHALA_CLOUD_API_KEY absent: use dry-run / --help only "
            "(no Phala CVM spend). Live review→eval requires the key."
        )
    else:
        note = "Phala key present in env (value not shown). Prefer dry-run before deploy."
    return SelfDeployStatus(
        module=SELFDEPLOY_MODULE,
        importable=importable,
        phala_key_present=phala,
        openrouter_key_present=openrouter,
        recommended_model=DEFAULT_OPENROUTER_MODEL,
        money_cap_usd=DEFAULT_MONEY_CAP_USD,
        invoke=f"python -m {SELFDEPLOY_MODULE}",
        note=note,
    )


def run_selfdeploy(
    args: Sequence[str],
    *,
    dry_run_hint: bool = True,
) -> int:
    """Shell to ``python -m agent_challenge.selfdeploy`` with miner args.

    Returns process exit code. Refuses to invent credentials. Prefer ``--help``
    or documented dry-run flags when ``PHALA_CLOUD_API_KEY`` is missing.
    """
    if not selfdeploy_importable():
        print(
            "error: agent_challenge.selfdeploy is not importable. "
            "Install BaseIntelligence/agent-challenge first.",
            file=sys.stderr,
        )
        return 2
    cmd = [sys.executable, "-m", SELFDEPLOY_MODULE, *args]
    if dry_run_hint and not _env_present("PHALA_CLOUD_API_KEY"):
        # Do not force-inject dry-run (CLI flags differ by subcommand); warn only.
        print(
            "warning: PHALA_CLOUD_API_KEY not set; live Phala mutate will fail. "
            "Use --help or dry-run path from docs/miner/self-deploy.md.",
            file=sys.stderr,
        )
    try:
        completed = subprocess.run(cmd, check=False)
    except OSError as exc:
        print(f"error: failed to invoke selfdeploy: {exc}", file=sys.stderr)
        return 2
    return int(completed.returncode)


def selfdeploy_help() -> int:
    """Run ``python -m agent_challenge.selfdeploy --help`` if available."""
    return run_selfdeploy(["--help"], dry_run_hint=False)
