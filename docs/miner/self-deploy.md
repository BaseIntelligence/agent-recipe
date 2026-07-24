# Phala self-deploy (agent-challenge)

> **This file is a miner-facing map.** The full implementation and flag surface
> live in [BaseIntelligence/agent-challenge](https://github.com/BaseIntelligence/agent-challenge)
> under `python -m agent_challenge.selfdeploy` and
> `docs/miner/self-deploy.md` in that repo.

agent-recipe does **not** vendor the agent-challenge service. Install the package,
then run the module.

## Install challenge package

```bash
git clone https://github.com/BaseIntelligence/agent-challenge.git
cd agent-challenge
pip install -e .
python -m agent_challenge.selfdeploy --help
```

From agent-recipe (after the install above):

```bash
agent-recipe selfdeploy-status --json
agent-recipe selfdeploy-help
agent-recipe selfdeploy -- --help
```

## Production model

- **Plane:** Phala Cloud **Intel TDX CPU** CVMs (no GPU on this product path).
- **Miner funds** attested **review** then, after verified `allow`, attested **eval**.
- **Validator** owns measurement allowlists, golden key-release, quote verification.
- **Money cap:** hard preference **$20**; prefer `tdx.small` / `tdx.medium`.
- **Secrets:** `OPENROUTER_API_KEY` enters via Phala **encrypted_env** (never compose plaintext).
- **Gateway:** production refuses Base LLM gateway; OpenRouter-in-TEE only.

## Credentials

| Secret | Required for | Notes |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | Live review/eval LLM | Encrypt into CVM; never commit |
| `PHALA_CLOUD_API_KEY` | Live CVM create/teardown | Host env only; never print |
| Miner hotkey signing | prepare/deploy auth | Remote-sign preferred |

When `PHALA_CLOUD_API_KEY` is **absent**, only run `--help` / documented dry-run
paths. Do not attempt live `deploy` without a budget decision.

```bash
# Safe discovery
unset PHALA_CLOUD_API_KEY   # or simply leave unset
python -m agent_challenge.selfdeploy --help
agent-recipe selfdeploy-status --json
# Expect: phala_key_present=false
```

## Ordered lifecycle

```text
review: prepare → deploy → deployed/result → (need verified allow)
eval:   prepare → deploy → result
always: teardown (review + eval) when finished
```

Illustrative **auto-sign** review deploy shape (exact flags: challenge `--help`):

```bash
export OPENROUTER_API_KEY=...      # not logged
export PHALA_CLOUD_API_KEY=...     # host only

python -m agent_challenge.selfdeploy review deploy \
  --base-url https://<challenge-host> \
  --submission-id <id> \
  --hotkey <miner-ss58> \
  --auto-sign \
  --openrouter-key-env OPENROUTER_API_KEY \
  --phala-api https://cloud-api.phala.com/api/v1 \
  --review-instance-type tdx.small \
  --eval-instance-type tdx.small \
  --money-cap-usd 20
```

Only proceed to **eval deploy** after review returns a **verified allow**.
Reject / escalate / expiry / attestation failure must not create benchmark work.

## Model pin

| Pin | Value |
| --- | --- |
| Documented OpenRouter model | `x-ai/grok-4.5` |

Confirm against current agent-challenge measurement/docs before spending. agent-recipe
exposes this pin via `agent-recipe info` for miner navigation consistency with prism-recipe.

## Dry-run vs live

| Mode | Phala spend | When |
| --- | --- | --- |
| `--help` / unit tests / offline | No | Always safe |
| Documented `--dry-run` prepare paths | No | CI / rehearsal |
| `deploy` without dry-run | **Yes** | Only with key + budget |

agent-recipe `selfdeploy-status` reports `phala_key_present` as a boolean only
(never key material).

## Failure hygiene

- Tear down CVMs after failures and successes.
- Do not paste prepare capability tokens into tickets or git.
- Prefer challenge repo docs if flags drift; this map is intentionally thin.

## Related docs

- Challenge self-deploy (authoritative):  
  https://github.com/BaseIntelligence/agent-challenge/blob/main/docs/miner/self-deploy.md
- Challenge TEE concepts:  
  https://github.com/BaseIntelligence/agent-challenge/blob/main/docs/miner/attestation-tee.md
- This recipe security: [../security.md](../security.md)
