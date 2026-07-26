"""Contract tests for the measured eval image surface (T1 / T0 §5).

Scenarios:
  S1 — Dockerfile ENTRYPOINT + digest-pinned base + golden via build-context
  S2 — Never COPY golden/ from agent-recipe tree; never docker.io
  S3 — publish-eval-image workflow co-pins refs + reproducible build flags
  S5 — Python 3.12 alignment in pyproject
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from agent_recipe.config import repo_root

BASE_DIGEST = (
    "python:3.12-slim@sha256:423ed6ab25b1921a477529254bfeeabf5855151dc2c3141699a1bfc852199fbf"
)
IMAGE_NAME = "ghcr.io/baseintelligence/agent-challenge-canonical"
GOLDEN_ASSETS_NAME = "ghcr.io/baseintelligence/agent-challenge-golden-assets"
ENTRYPOINT_JSON = '["python", "-m", "agent_challenge.canonical.entrypoint"]'
DIGEST_PIN_RE = re.compile(r"@sha256:[0-9a-f]{64}")
# Forbidden: COPY golden/ from the default build context (repo tree).
# Allowed: COPY --from=golden_assets ... golden/...
_FORBIDDEN_COPY_GOLDEN_FROM_REPO = re.compile(
    r"^\s*COPY\s+(?!.*--from=)(?=.*\bgolden/)",
    re.MULTILINE,
)
_FORBIDDEN_COPY_TASK_CACHE_FROM_REPO = re.compile(
    r"^\s*COPY\s+(?!.*--from=)(?=.*live-task-cache)",
    re.MULTILINE,
)


@pytest.fixture(scope="module")
def root() -> Path:
    return repo_root()


@pytest.fixture(scope="module")
def dockerfile(root: Path) -> Path:
    path = root / "Dockerfile"
    assert path.is_file(), "agent-recipe/Dockerfile must exist (T1 eval image)"
    return path


@pytest.fixture(scope="module")
def dockerfile_text(dockerfile: Path) -> str:
    return dockerfile.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def workflow_path(root: Path) -> Path:
    path = root / ".github" / "workflows" / "publish-eval-image.yml"
    assert path.is_file(), "publish-eval-image.yml must exist"
    return path


@pytest.fixture(scope="module")
def workflow_text(workflow_path: Path) -> str:
    return workflow_path.read_text(encoding="utf-8")


# --- S1 happy path -----------------------------------------------------------


def test_dockerfile_base_image_is_digest_pinned(dockerfile_text: str) -> None:
    assert BASE_DIGEST in dockerfile_text
    assert "ARG BASE_IMAGE=" in dockerfile_text
    # Default BASE_IMAGE value must carry @sha256:
    m = re.search(r"ARG\s+BASE_IMAGE=(\S+)", dockerfile_text)
    assert m is not None
    assert DIGEST_PIN_RE.search(m.group(1)), m.group(1)


def test_dockerfile_entrypoint_is_canonical_module(dockerfile_text: str) -> None:
    # JSON-exec form required (no shell).
    assert f"ENTRYPOINT {ENTRYPOINT_JSON}" in dockerfile_text.replace(" ", "").replace(
        ENTRYPOINT_JSON.replace(" ", ""), ""
    ) or 'ENTRYPOINT ["python", "-m", "agent_challenge.canonical.entrypoint"]' in dockerfile_text
    assert "agent_challenge.canonical.entrypoint" in dockerfile_text


def test_dockerfile_copies_golden_only_from_named_build_context(dockerfile_text: str) -> None:
    assert "COPY --from=golden_assets" in dockerfile_text
    assert "dataset-digest.json" in dockerfile_text
    assert "live-registry-refs.json" in dockerfile_text
    assert "tbench-2.1-oracle.json.enc" in dockerfile_text
    assert "/opt/agent-challenge/golden/" in dockerfile_text
    assert "/opt/agent-challenge/task-cache/" in dockerfile_text
    assert "ln -sfn /opt/agent-challenge/golden /app/golden" in dockerfile_text


def test_dockerfile_obtains_agent_challenge_from_build_context(dockerfile_text: str) -> None:
    """Orchestrator code comes from pinned agent_challenge context, not vendored forever."""
    assert "COPY --from=agent_challenge" in dockerfile_text
    assert "canonical-requirements.txt" in dockerfile_text or "requirements.txt" in dockerfile_text
    assert "COPY --from=agent_challenge src" in dockerfile_text or re.search(
        r"COPY\s+--from=agent_challenge\s+src\b", dockerfile_text
    )


# --- S2 edge: never bake golden from this repo --------------------------------


def test_dockerfile_must_not_copy_golden_from_repo_context(dockerfile_text: str) -> None:
    bad = _FORBIDDEN_COPY_GOLDEN_FROM_REPO.findall(dockerfile_text)
    assert bad == [], f"forbidden COPY golden/ from repo context: {bad}"
    bad_cache = _FORBIDDEN_COPY_TASK_CACHE_FROM_REPO.findall(dockerfile_text)
    assert bad_cache == [], f"forbidden COPY live-task-cache from repo: {bad_cache}"


def test_dockerfile_and_workflow_have_no_docker_io(dockerfile_text: str, workflow_text: str) -> None:
    for label, text in (("Dockerfile", dockerfile_text), ("workflow", workflow_text)):
        assert "docker.io" not in text, f"docker.io forbidden in {label} (D6)"


def test_no_golden_payload_tracked_in_agent_recipe(root: Path) -> None:
    """Golden ciphertext / task-cache must never land in agent-recipe git tree."""
    forbidden_names = {
        "dataset-digest.json",
        "live-registry-refs.json",
        "tbench-2.1-oracle.json.enc",
        "tbench-2.1-oracle.json",
    }
    skip = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"}
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip for part in path.parts):
            continue
        if path.name in forbidden_names:
            hits.append(str(path.relative_to(root)))
        if "live-task-cache" in path.parts and path.suffix not in {".py", ".md", ".yml"}:
            # Allow docs mentioning the name; forbid actual cache trees.
            if path.suffix == "" or path.parent.name not in {"docs", "tests"}:
                if "live-task-cache" in {p for p in path.parts}:
                    # Only flag if under a live-task-cache directory that looks like payload
                    if any(p == "live-task-cache" for p in path.parts):
                        rel = path.relative_to(root)
                        if rel.parts[0] not in {"docs", "tests", ".github"}:
                            hits.append(str(rel))
    assert hits == [], f"golden/task-cache payload must not be tracked: {hits}"


# --- S3 workflow contract -----------------------------------------------------


def test_workflow_targets_canonical_ghcr_image(workflow_text: str) -> None:
    assert IMAGE_NAME in workflow_text
    assert GOLDEN_ASSETS_NAME in workflow_text
    assert "packages: write" in workflow_text or "packages:write" in workflow_text.replace(" ", "")


def test_workflow_co_pins_agent_challenge_and_golden_assets(workflow_text: str) -> None:
    assert "AGENT_CHALLENGE_REF" in workflow_text
    assert "GOLDEN_ASSETS_REF" in workflow_text
    # Build must pin golden by digest (placeholder ok until first publish).
    assert "@sha256:" in workflow_text or "sha256:" in workflow_text


def test_workflow_reproducible_build_flags(workflow_text: str) -> None:
    assert "SOURCE_DATE_EPOCH" in workflow_text
    assert "1700000000" in workflow_text
    assert "provenance=false" in workflow_text or "provenance: false" in workflow_text
    assert "sbom=false" in workflow_text or "sbom: false" in workflow_text
    assert "rewrite-timestamp" in workflow_text


def test_workflow_pulls_golden_via_oras_not_git_copy(workflow_text: str) -> None:
    assert "oras pull" in workflow_text
    assert "--build-context" in workflow_text
    assert "golden_assets" in workflow_text
    assert "agent_challenge" in workflow_text


def test_workflow_documents_public_package(workflow_text: str) -> None:
    lowered = workflow_text.lower()
    assert "public" in lowered
    assert "package" in lowered


# --- S5 python 3.12 -----------------------------------------------------------


def test_pyproject_requires_python_312(root: Path) -> None:
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert 'requires-python = ">=3.12"' in text
    assert 'target-version = "py312"' in text


def test_docs_mention_golden_assets_ref_pin(root: Path) -> None:
    candidates = [
        root / "README.md",
        root / "docs" / "architecture.md",
        root / "docs" / "eval-image.md",
    ]
    blob = "\n".join(p.read_text(encoding="utf-8") for p in candidates if p.is_file())
    assert "GOLDEN_ASSETS_REF" in blob
    assert GOLDEN_ASSETS_NAME in blob or "agent-challenge-golden-assets" in blob
    assert IMAGE_NAME in blob or "agent-challenge-canonical" in blob
