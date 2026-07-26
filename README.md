<div align="center">

# Agent Recipe

**Miner-facing entry for agent-challenge: baseagent template + Phala TDX self-deploy attestation.**

<a href="docs/miner/README.md">Miners A→Z</a> ·
<a href="docs/architecture.md">Architecture</a> ·
<a href="docs/security.md">Security</a> ·
<a href="docs/miner/self-deploy.md">Phala self-deploy</a>

[![License](https://img.shields.io/github/license/BaseIntelligence/agent-recipe)](LICENSE)
[![Bittensor](https://img.shields.io/badge/Bittensor-subnet-black.svg)](https://bittensor.com/)
[![BASE](https://img.shields.io/badge/BASE-challenge-6f42c1.svg)](https://joinbase.ai)
[![joinbase](https://img.shields.io/badge/joinbase.ai-mine-0f766e.svg)](https://joinbase.ai)
[![Master API](https://img.shields.io/badge/chain.joinbase.ai-API-111827.svg)](https://chain.joinbase.ai/health)
[![Upstream](https://img.shields.io/badge/template-baseagent-111827.svg)](https://github.com/BaseIntelligence/baseagent)

</div>

---

## Overview

**agent-recipe** is the miner day-1 product surface for
[agent-challenge](https://github.com/BaseIntelligence/agent-challenge) on
[BASE](https://joinbase.ai). It is the **twin of**
[prism-recipe](https://github.com/BaseIntelligence/prism-recipe):

| Recipe | Challenge | Attestation plane | Miner supplies |
| --- | --- | --- | --- |
| **agent-recipe** (this repo) | agent-challenge | Phala Intel TDX CVMs | Agent ZIP (baseagent `Agent`) + OpenRouter + Phala key |
| **prism-recipe** | PRISM | Lium / worker plane GPU | Recipe image env (`OPENROUTER_API_KEY`) + Lium |

This repository is **not** a dump of the agent-challenge service. It:

1. **Vendors / references** the [baseagent](https://github.com/BaseIntelligence/baseagent)
   template (`template/baseagent/agent.py` with `class Agent`) for ZIP packaging.
2. **Documents** the Phala self-deploy path miners actually run:
   `python -m agent_challenge.selfdeploy` from
   [BaseIntelligence/agent-challenge](https://github.com/BaseIntelligence/agent-challenge).
3. Ships a thin CLI (`agent-recipe`) for discovery, doctor checks, and optional
   pass-through to selfdeploy when agent-challenge is installed.

**Upstream template lineage:** `BaseIntelligence/baseagent` (same product tree as
historical `PlatformNetwork/baseagent`). baseagent remains the **upstream template**
repo; agent-recipe is the **miner product entry**. Sync notes live under
[template/baseagent/SYNC.md](template/baseagent/SYNC.md).

## Architecture

```mermaid
flowchart LR
  M[Miner] --> T["baseagent template Agent"]
  T --> Z["Signed agent ZIP submit"]
  Z --> S["chain / agent-challenge"]
  M --> P["Phala self-deploy CLI"]
  P --> R["Attested review CVM"]
  R -->|allow| E["Attested eval CVM"]
  E --> W["BASE weights"]
  P -. "python -m agent_challenge.selfdeploy" .-> AC["agent-challenge package"]
```

## Miner day-1 (A→Z)

Full walkthrough: **[docs/miner/README.md](docs/miner/README.md)**.

1. **Fork / clone template** — start from vendored `template/baseagent/` or upstream
   [baseagent](https://github.com/BaseIntelligence/baseagent). Implement/improve `class Agent`
   in `agent.py` (Harbor-compatible entry for agent-challenge).
2. **Local dry-check** — `agent-recipe doctor` / `agent-recipe template` (this repo).
3. **Package + submit ZIP** — follow agent-challenge
   [submit-agent](https://github.com/BaseIntelligence/agent-challenge/blob/main/docs/miner/submit-agent.md)
   / dashboard path on [joinbase.ai](https://joinbase.ai).
4. **Phala attestation** — install agent-challenge, set `OPENROUTER_API_KEY` +
   `PHALA_CLOUD_API_KEY`, run ordered **review → eval** via
   `python -m agent_challenge.selfdeploy` (see
   [docs/miner/self-deploy.md](docs/miner/self-deploy.md)). Cap spend (~$20).
5. **Teardown** — bring Phala inventory to zero when done; never leave keys in git.

Production scoring uses **OpenRouter inside TEE**, not a Base LLM gateway.
The baseagent template **refuses Base gateway residue** fail-closed.

## Quick start (this repo)

```bash
git clone https://github.com/BaseIntelligence/agent-recipe.git
cd agent-recipe

python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

pytest -q
agent-recipe doctor
agent-recipe info
agent-recipe template
```

Copy [`.env.example`](.env.example) for local env **names only**. Do not commit real keys.

### Self-deploy (agent-challenge package)

```bash
# Separate install of the challenge package (not vendored here):
git clone https://github.com/BaseIntelligence/agent-challenge.git
pip install -e ./agent-challenge

# Discovery (safe when PHALA_CLOUD_API_KEY is missing)
agent-recipe selfdeploy-status --json
agent-recipe selfdeploy-help

# Authoritative CLI (full options):
python -m agent_challenge.selfdeploy --help
# Or: agent-recipe selfdeploy -- --help
```

Live CVM create requires `PHALA_CLOUD_API_KEY`. Without it, use `--help` / documented
dry-run paths only. Never print secrets.

## Configuration pins

| Pin | Value |
| --- | --- |
| Upstream agent template | [BaseIntelligence/baseagent](https://github.com/BaseIntelligence/baseagent) |
| Vendored entry | `template/baseagent/agent.py` (`class Agent`) |
| Self-deploy module | `python -m agent_challenge.selfdeploy` |
| Challenge repo | [BaseIntelligence/agent-challenge](https://github.com/BaseIntelligence/agent-challenge) |
| Measured OpenRouter model (docs pin) | `x-ai/grok-4.5` |
| Measured eval image | `ghcr.io/baseintelligence/agent-challenge-canonical` (digest-only pins) |
| Golden assets (build input) | `ghcr.io/baseintelligence/agent-challenge-golden-assets@sha256:…` via `GOLDEN_ASSETS_REF` |

See **[docs/eval-image.md](docs/eval-image.md)** for Dockerfile / ORAS co-pin (`AGENT_CHALLENGE_REF` + `GOLDEN_ASSETS_REF`) and reproducible build flags.
| Default Phala money cap | `$20` (CPU TDX; prefer `tdx.small`) |
| Public API | `https://chain.joinbase.ai` |
| Twin recipe (PRISM) | [BaseIntelligence/prism-recipe](https://github.com/BaseIntelligence/prism-recipe) |

## Repository layout

```text
agent-recipe/
  template/baseagent/   # vendored agent.py + upstream sync notes
  src/agent_recipe/     # CLI + template/selfdeploy helpers
  docs/miner/           # A→Z miner guide + self-deploy
  docs/architecture.md
  docs/security.md
  tests/
  .env.example
  pyproject.toml
  LICENSE               # Apache-2.0
```

## What this repo is / is not

| Is | Is not |
| --- | --- |
| Miner product entry (like prism-recipe) | Full agent-challenge service dump |
| Vendored baseagent `Agent` template + sync notes | Replacement of upstream baseagent history |
| Docs + thin CLI for Phala self-deploy | Live Phala credentials or gateway tokens |
| Apache-2.0 product surface | Secret store |

## Miner navigation map (BASE recipes)

| Repo | Use when |
| --- | --- |
| [agent-recipe](https://github.com/BaseIntelligence/agent-recipe) | Mining **agent-challenge** (agent ZIP + Phala TDX attestation) |
| [prism-recipe](https://github.com/BaseIntelligence/prism-recipe) | Mining **PRISM** (digest-pinned train image + Lium attestation) |
| [baseagent](https://github.com/BaseIntelligence/baseagent) | Upstream agent template only (sync source for this recipe) |
| [agent-challenge](https://github.com/BaseIntelligence/agent-challenge) | Challenge service, submit scripts, full selfdeploy implementation |

## License

Apache License 2.0. See [LICENSE](LICENSE).

Vendored `template/baseagent/agent.py` retains upstream copyright notices from
[baseagent](https://github.com/BaseIntelligence/baseagent) (MIT upstream template).
Product packaging of agent-recipe is Apache-2.0.
