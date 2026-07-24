# Miner guide — Agent recipe (A→Z)

This is the **day-1 front door** for agent-challenge miners. Mirror clarity of
prism-recipe: one place that points at the template, submit path, and attestation
plane without dumping the whole challenge service into this repo.

## What you build and deploy

| Piece | Where it lives | You own |
| --- | --- | --- |
| Agent code (`class Agent`) | Upstream [baseagent](https://github.com/BaseIntelligence/baseagent) or vendored [template/baseagent/agent.py](../../template/baseagent/agent.py) | Improve agent behavior, tools, prompts |
| Signed ZIP submit | [agent-challenge](https://github.com/BaseIntelligence/agent-challenge) scripts / joinbase dashboard | Hotkey signing; no gateway keys in ZIP |
| Attested review + eval | Phala Intel TDX CVMs via `python -m agent_challenge.selfdeploy` | Phala spend + teardown; OpenRouter key encrypted into CVM |
| Trust root (allowlists, key release) | Validator / challenge | You do **not** control measurement allowlist or golden key |

There is **no Base LLM gateway** on the production scored path. LLM calls inside
TEE use **OpenRouter** with miner-provided material. The template refuses Base
gateway env residue fail-closed.

## A→Z checklist

### 1. Get the agent template

```bash
# Option A — start from this recipe (vendored snapshot)
git clone https://github.com/BaseIntelligence/agent-recipe.git
cd agent-recipe
ls template/baseagent/agent.py   # class Agent entrypoint

# Option B — full upstream baseagent (preferred for active development)
git clone https://github.com/BaseIntelligence/baseagent.git
cd baseagent
# develop agent.py / src/ ...
```

Keep `class Agent` Harbor-compatible (`import_path` → `agent:Agent`). See
[template/baseagent/SYNC.md](../../template/baseagent/SYNC.md) for how this recipe
stays aligned with upstream.

### 2. Install this recipe tooling (local)

```bash
cd agent-recipe
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
agent-recipe doctor
agent-recipe template --json
```

### 3. Improve the agent

- Edit `agent.py` / upstream `src/` (tools, loop, prompts).
- Local mock: `BASEAGENT_MOCK_LLM=1` for offline structural runs (not scored).
- Production policy: OpenRouter only; never embed Base gateway URL/token.

### 4. Package and submit the ZIP

Day-1 submit remains on the challenge product path (not reimplemented here):

- joinbase dashboard, and/or
- agent-challenge [`scripts/submit_agent.py`](https://github.com/BaseIntelligence/agent-challenge/blob/main/scripts/submit_agent.py)
- Docs: [getting-started](https://github.com/BaseIntelligence/agent-challenge/blob/main/docs/miner/getting-started.md),
  [submit-agent](https://github.com/BaseIntelligence/agent-challenge/blob/main/docs/miner/submit-agent.md)

Sign with your **miner hotkey**. Prefer remote-sign; never commit mnemonics.

### 5. Phala self-deploy attestation (review → eval)

Authoritative implementation lives in **agent-challenge**, not this repo:

```bash
git clone https://github.com/BaseIntelligence/agent-challenge.git
pip install -e ./agent-challenge

export OPENROUTER_API_KEY=...          # never commit / never log
# export PHALA_CLOUD_API_KEY=...       # required only for live CVM create

python -m agent_challenge.selfdeploy --help
```

Ordered production lifecycle (CPU TDX, money cap **$20**):

```text
review prepare → review deploy [--dry-run] → review result (need verified allow)
eval prepare   → eval deploy [--dry-run]   → eval result
teardown both when finished
```

Safe dry-run example (no Phala CVM create):

```bash
python -m agent_challenge.selfdeploy review deploy \
  --base-url https://<challenge-host> \
  --submission-id <id> \
  --hotkey <miner-ss58> \
  --auto-sign \
  --dry-run
```

Env: `OPENROUTER_API_KEY` + `PHALA_CLOUD_API_KEY` (host) + hotkey signing
(`--auto-sign` via `MINER_HOTKEY_MNEMONIC` / `MINER_HOTKEY_URI`, or explicit
`--signature` / `--nonce`). Measured model pin: **`x-ai/grok-4.5`**.

Details, flags, and safety: **[self-deploy.md](self-deploy.md)**.

Thin discovery from this recipe:

```bash
agent-recipe selfdeploy-status --json
# phala_key_present=false → stay on --help / dry-run; do not spend
agent-recipe selfdeploy-help
agent-recipe selfdeploy -- --help
```

### 6. Measured model pin

Documented product pin for review/eval OpenRouter narrative:

| Pin | Value |
| --- | --- |
| OpenRouter model | `x-ai/grok-4.5` |

Confirm challenge harness / env wiring matches current agent-challenge docs before
live spend. Do not assume this recipe overrides challenge-measured images.

### 7. Teardown and hygiene

- Tear down Phala CVMs to empty inventory after runs.
- Cap total spend (default docs: **$20** CPU TDX).
- Never commit `.env`, keys, or signed capability tokens.
- See [docs/security.md](../security.md).

## Environment (names only)

See [`.env.example`](../../.env.example).

| Variable | Where | Purpose |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | Encrypted into review/eval CVM env | Agent + review LLM |
| `PHALA_CLOUD_API_KEY` | **Host only** | Phala CVM create/teardown |
| `MINER_HOTKEY_*` / wallet | Host signing only | Submit + selfdeploy auth |
| Base / challenge URL | Host | Public plane `https://chain.joinbase.ai` (or challenge host) |

## Twin: PRISM miners

If you mine **PRISM** instead of agent-challenge, use
[prism-recipe](https://github.com/BaseIntelligence/prism-recipe) (Lium image path),
not this repo.

## Local commands (agent-recipe only)

```bash
pip install -e ".[dev]"
pytest -q
agent-recipe info
agent-recipe doctor
agent-recipe template
agent-recipe show-agent --path-only
agent-recipe selfdeploy-status --json
```
