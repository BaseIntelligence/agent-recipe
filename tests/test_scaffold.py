"""Scaffold tests for agent-recipe (no network, no secrets)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from agent_recipe import (
    DEFAULT_OPENROUTER_MODEL,
    SELFDEPLOY_MODULE,
    UPSTREAM_BASEAGENT,
    __version__,
)
from agent_recipe.cli import main
from agent_recipe.config import DEFAULT_MONEY_CAP_USD, repo_root, template_agent_path
from agent_recipe.selfdeploy import probe_selfdeploy
from agent_recipe.template_ref import load_template_info


def test_version_semver_shape() -> None:
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(p.isdigit() for p in parts)


def test_openrouter_model_pin() -> None:
    assert DEFAULT_OPENROUTER_MODEL == "x-ai/grok-4.5"


def test_upstream_urls() -> None:
    assert "baseagent" in UPSTREAM_BASEAGENT
    assert SELFDEPLOY_MODULE == "agent_challenge.selfdeploy"


def test_template_agent_present() -> None:
    path = template_agent_path()
    assert path.is_file(), f"missing vendored template at {path}"
    info = load_template_info()
    assert info.exists is True
    assert info.has_agent_class is True
    assert info.refuse_gateway_documented is True
    assert info.upstream_commit
    assert len(info.upstream_commit) >= 7


def test_docs_layout() -> None:
    root = repo_root()
    for rel in (
        "README.md",
        "docs/miner/README.md",
        "docs/miner/self-deploy.md",
        "docs/architecture.md",
        "docs/security.md",
        ".env.example",
        "LICENSE",
        "template/baseagent/SYNC.md",
    ):
        assert (root / rel).is_file(), rel


def test_readme_mentions_miner_path() -> None:
    text = (repo_root() / "README.md").read_text(encoding="utf-8")
    assert "baseagent" in text.lower()
    assert "selfdeploy" in text.lower() or "self-deploy" in text.lower()
    assert "Phala" in text or "phala" in text.lower()
    assert "prism-recipe" in text
    assert "agent-challenge" in text


def test_miner_guide_a_to_z() -> None:
    text = (repo_root() / "docs" / "miner" / "README.md").read_text(encoding="utf-8")
    assert "A→Z" in text or "A->Z" in text or "checklist" in text.lower()
    assert "class Agent" in text or "agent.py" in text
    assert "agent_challenge.selfdeploy" in text
    assert "OPENROUTER_API_KEY" in text
    assert "PHALA_CLOUD_API_KEY" in text


def test_self_deploy_doc_end_to_end() -> None:
    text = (repo_root() / "docs" / "miner" / "self-deploy.md").read_text(encoding="utf-8")
    assert "review deploy" in text
    assert "eval deploy" in text
    assert "--dry-run" in text
    assert "--money-cap-usd 20" in text or "money-cap-usd 20" in text
    assert "OPENROUTER_API_KEY" in text
    assert "PHALA_CLOUD_API_KEY" in text
    assert "x-ai/grok-4.5" in text
    assert "tdx.small" in text
    assert "auto-sign" in text
    assert "encrypted_env" in text or "encrypted env" in text.lower()
    assert "Base LLM gateway" in text or "Base gateway" in text
    # No redaction-artifact double-star junk from bad paste
    assert "OPENROUTER_API_KEY *" not in text
    assert "gateway keys" not in text.lower() or "no gateway" in text.lower()


def test_env_example_has_no_secret_values() -> None:
    text = (repo_root() / ".env.example").read_text(encoding="utf-8")
    for line in text.splitlines():
        if "=" not in line or line.strip().startswith("#"):
            continue
        _k, _, val = line.partition("=")
        # Values should be empty or non-secret placeholders
        assert "sk-" not in val
        assert "phala_" not in val.lower() or val.strip() == ""


def test_probe_selfdeploy_never_needs_keys() -> None:
    # Ensure missing keys are reported without throwing.
    os.environ.pop("PHALA_CLOUD_API_KEY", None)
    status = probe_selfdeploy()
    assert status.module == "agent_challenge.selfdeploy"
    assert status.recommended_model == "x-ai/grok-4.5"
    assert status.money_cap_usd == DEFAULT_MONEY_CAP_USD
    assert status.phala_key_present is False
    d = status.as_dict()
    dumped = json.dumps(d)
    # Note may mention the env *name*; must never contain secret-shaped values.
    assert "sk-or-" not in dumped
    assert "sk-ant-" not in dumped
    assert "BEGIN PRIVATE" not in dumped
    # No assignment/value of the Phala key in the probe payload
    assert "PHALA_CLOUD_API_KEY=" not in dumped


def test_cli_doctor(capsys) -> None:
    code = main(["doctor"])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    assert out["checks"]["template_agent_py"] is True
    assert out["pins"]["openrouter_model"] == "x-ai/grok-4.5"


def test_cli_info(capsys) -> None:
    code = main(["info"])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["name"] == "agent-recipe"
    assert out["template"]["has_agent_class"] is True
    assert "selfdeploy" in out


def test_cli_template(capsys) -> None:
    code = main(["template", "--json"])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["has_agent_class"] is True


def test_cli_selfdeploy_status(capsys) -> None:
    code = main(["selfdeploy-status", "--json"])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["phala_key_present"] is False or isinstance(out["phala_key_present"], bool)
    assert out["recommended_model"] == "x-ai/grok-4.5"


def test_no_secrets_in_tracked_tree() -> None:
    root = repo_root()
    # Build markers without embedding full strings in a way that fools scans.
    secret_patterns = (
        "BEGIN " + "PRIVATE KEY",
        "BEGIN RSA " + "PRIVATE KEY",
        "sk-or-" + "v1-",
        "sk-ant-",
    )
    skip_dirs = {".git", ".venv", "__pycache__", ".pytest_cache", ".egg-info", "dist", "build"}
    skip_files = {Path(__file__).resolve()}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.resolve() in skip_files:
            continue
        if any(part in skip_dirs or part.endswith(".egg-info") for part in path.parts):
            continue
        if path.suffix in {".pyc", ".png", ".zip"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for marker in secret_patterns:
            assert marker not in text, f"{marker} in {path}"
        # Disallow filled PHALA key assignments (empty OK in .env.example)
        key_name = "PHALA_CLOUD_API_KEY"
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if stripped.startswith(key_name + "="):
                val = stripped.split("=", 1)[1].strip().strip("\"'")
                assert val == "", f"non-empty PHALA key assignment in {path}"
