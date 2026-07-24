"""CLI entry for agent-recipe (miner product twin of prism-recipe)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_recipe import __version__
from agent_recipe.config import (
    DEFAULT_BASE_API_URL,
    DEFAULT_MONEY_CAP_USD,
    DEFAULT_OPENROUTER_MODEL,
    UPSTREAM_BASEAGENT_URL,
    repo_root,
)
from agent_recipe.selfdeploy import probe_selfdeploy, run_selfdeploy, selfdeploy_help
from agent_recipe.template_ref import load_template_info


def _cmd_info(_: argparse.Namespace) -> int:
    info = {
        "name": "agent-recipe",
        "version": __version__,
        "role": "miner-facing entry for agent-challenge (prism-recipe twin)",
        "upstream_baseagent": UPSTREAM_BASEAGENT_URL,
        "selfdeploy_module": "agent_challenge.selfdeploy",
        "default_openrouter_model": DEFAULT_OPENROUTER_MODEL,
        "default_base_api_url": DEFAULT_BASE_API_URL,
        "money_cap_usd": DEFAULT_MONEY_CAP_USD,
        "template": load_template_info().as_dict(),
        "selfdeploy": probe_selfdeploy().as_dict(),
        "docs": {
            "miner": "docs/miner/README.md",
            "self_deploy": "docs/miner/self-deploy.md",
            "architecture": "docs/architecture.md",
            "security": "docs/security.md",
        },
    }
    print(json.dumps(info, indent=2))
    return 0


def _cmd_template(args: argparse.Namespace) -> int:
    info = load_template_info()
    if args.json:
        print(json.dumps(info.as_dict(), indent=2))
    else:
        print(f"path: {info.path}")
        print(f"exists: {info.exists}")
        print(f"has_agent_class: {info.has_agent_class}")
        print(f"upstream: {info.upstream_url}")
        print(f"upstream_commit: {info.upstream_commit or 'unknown'}")
        print(f"refuse_gateway: {info.refuse_gateway_documented}")
    if not info.exists or not info.has_agent_class:
        return 2
    return 0


def _cmd_show_agent(args: argparse.Namespace) -> int:
    info = load_template_info()
    root = repo_root()
    path = root / info.path
    if not path.is_file():
        print(f"error: template missing at {path}", file=sys.stderr)
        return 2
    if args.path_only:
        print(path)
        return 0
    # Print first N lines for local inspection (no secrets in template).
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    limit = max(1, int(args.lines))
    for line in lines[:limit]:
        print(line)
    if len(lines) > limit:
        print(f"... ({len(lines) - limit} more lines; full file: {path})")
    return 0


def _cmd_selfdeploy_status(args: argparse.Namespace) -> int:
    status = probe_selfdeploy()
    if args.json:
        print(json.dumps(status.as_dict(), indent=2))
    else:
        print(f"module: {status.module}")
        print(f"importable: {status.importable}")
        print(f"phala_key_present: {status.phala_key_present}")
        print(f"openrouter_key_present: {status.openrouter_key_present}")
        print(f"recommended_model: {status.recommended_model}")
        print(f"money_cap_usd: {status.money_cap_usd}")
        print(f"invoke: {status.invoke}")
        print(f"note: {status.note}")
    # Exit 0 even when key missing (discovery is not failure).
    return 0


def _cmd_selfdeploy_help(_: argparse.Namespace) -> int:
    code = selfdeploy_help()
    if code != 0 and not probe_selfdeploy().importable:
        print(
            "\nHint: clone https://github.com/BaseIntelligence/agent-challenge "
            "and `pip install -e .` then re-run `agent-recipe selfdeploy-help`.\n"
            "See docs/miner/self-deploy.md for dry-run and live review→eval steps.",
            file=sys.stderr,
        )
    return code


def _cmd_selfdeploy(args: argparse.Namespace) -> int:
    # Remaining args after subcommand — pass through.
    passthrough = list(args.selfdeploy_args or [])
    if not passthrough:
        print(
            "usage: agent-recipe selfdeploy -- <agent_challenge.selfdeploy args...>\n"
            "example: agent-recipe selfdeploy -- --help\n"
            "docs: docs/miner/self-deploy.md",
            file=sys.stderr,
        )
        return 2
    return run_selfdeploy(passthrough)


def _cmd_doctor(_: argparse.Namespace) -> int:
    """Local checklist without spending Phala credits."""
    template = load_template_info()
    status = probe_selfdeploy()
    checks = [
        ("template_agent_py", template.exists and template.has_agent_class),
        ("refuse_gateway_in_template", template.refuse_gateway_documented),
        ("docs_miner", (repo_root() / "docs" / "miner" / "README.md").is_file()),
        ("docs_self_deploy", (repo_root() / "docs" / "miner" / "self-deploy.md").is_file()),
        ("env_example", (repo_root() / ".env.example").is_file()),
    ]
    print(json.dumps(
        {
            "ok": all(ok for _, ok in checks),
            "checks": {name: ok for name, ok in checks},
            "template": template.as_dict(),
            "selfdeploy": status.as_dict(),
            "pins": {
                "openrouter_model": DEFAULT_OPENROUTER_MODEL,
                "money_cap_usd": DEFAULT_MONEY_CAP_USD,
                "base_api_url": DEFAULT_BASE_API_URL,
            },
        },
        indent=2,
    ))
    return 0 if all(ok for _, ok in checks) else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-recipe",
        description=(
            "Miner entry for agent-challenge: vendored baseagent template + "
            "Phala self-deploy documentation (prism-recipe twin)."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("info", help="Print product pins + template + selfdeploy discovery JSON")
    p_t = sub.add_parser("template", help="Describe vendored baseagent template")
    p_t.add_argument("--json", action="store_true")
    p_show = sub.add_parser("show-agent", help="Show vendored template/baseagent/agent.py")
    p_show.add_argument("--lines", type=int, default=40)
    p_show.add_argument("--path-only", action="store_true")
    p_st = sub.add_parser("selfdeploy-status", help="Probe Phala self-deploy availability")
    p_st.add_argument("--json", action="store_true")
    sub.add_parser("selfdeploy-help", help="Run python -m agent_challenge.selfdeploy --help")
    p_sd = sub.add_parser(
        "selfdeploy",
        help="Pass-through to python -m agent_challenge.selfdeploy (requires install)",
    )
    p_sd.add_argument(
        "selfdeploy_args",
        nargs=argparse.REMAINDER,
        help="Args after -- forwarded to agent_challenge.selfdeploy",
    )
    sub.add_parser("doctor", help="Local scaffold checklist (no Phala spend)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # Strip leading -- from remainder style
    if getattr(args, "selfdeploy_args", None):
        raw = list(args.selfdeploy_args)
        if raw and raw[0] == "--":
            args.selfdeploy_args = raw[1:]
    handlers = {
        "info": _cmd_info,
        "template": _cmd_template,
        "show-agent": _cmd_show_agent,
        "selfdeploy-status": _cmd_selfdeploy_status,
        "selfdeploy-help": _cmd_selfdeploy_help,
        "selfdeploy": _cmd_selfdeploy,
        "doctor": _cmd_doctor,
    }
    handler = handlers.get(args.command)
    if handler is None:
        parser.print_help()
        return 2
    return handler(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
