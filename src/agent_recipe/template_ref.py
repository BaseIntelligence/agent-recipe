"""Locate and describe the vendored baseagent template."""

from __future__ import annotations

import ast
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from agent_recipe.config import (
    TEMPLATE_AGENT_PY,
    UPSTREAM_BASEAGENT_URL,
    repo_root,
    template_agent_path,
    template_upstream_commit,
)


@dataclass(frozen=True)
class TemplateInfo:
    """Snapshot of the vendored baseagent entrypoint."""

    path: str
    exists: bool
    has_agent_class: bool
    upstream_url: str
    upstream_commit: str | None
    refuse_gateway_documented: bool

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


_AGENT_CLASS_RE = re.compile(r"^\s*class\s+Agent\b", re.MULTILINE)
_GATEWAY_REFUSE_RE = re.compile(r"refuse_if_gateway_residue")


def load_template_info(root: Path | None = None) -> TemplateInfo:
    """Inspect vendored ``template/baseagent/agent.py`` without importing it."""
    base = root or repo_root()
    path = base / TEMPLATE_AGENT_PY if root is not None else template_agent_path()
    exists = path.is_file()
    text = path.read_text(encoding="utf-8") if exists else ""
    has_class = bool(_AGENT_CLASS_RE.search(text))
    if exists and text:
        # Structural check: module parses and defines Agent at module scope.
        try:
            tree = ast.parse(text, filename=str(path))
            has_class = any(
                isinstance(node, ast.ClassDef) and node.name == "Agent" for node in tree.body
            )
        except SyntaxError:
            has_class = False
    commit = None
    commit_path = path.parent / "UPSTREAM_COMMIT.txt"
    if commit_path.is_file():
        commit = commit_path.read_text(encoding="utf-8").strip() or None
    if commit is None:
        commit = template_upstream_commit()
    return TemplateInfo(
        path=str(path.relative_to(base)) if exists and base in path.parents else str(TEMPLATE_AGENT_PY),
        exists=exists,
        has_agent_class=has_class,
        upstream_url=UPSTREAM_BASEAGENT_URL,
        upstream_commit=commit,
        refuse_gateway_documented=bool(_GATEWAY_REFUSE_RE.search(text)),
    )
