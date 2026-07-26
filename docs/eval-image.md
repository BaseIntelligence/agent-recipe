# Measured eval image (agent-recipe)

This repository owns the **Dockerfile + GHCR publish workflow** for the measured
agent-challenge eval / orchestrator image (plan D7 / T0–T1).

| Image | Purpose |
| --- | --- |
| `ghcr.io/baseintelligence/agent-challenge-canonical` | Runtime eval image (digest-only pins in compose / validator) |
| `ghcr.io/baseintelligence/agent-challenge-golden-assets` | **Build input only** (ORAS artefact). Owned and published by [agent-challenge](https://github.com/BaseIntelligence/agent-challenge). |

## Co-pins (required)

Builds must set **both** of these together (same freeze):

| Env | Meaning |
| --- | --- |
| `AGENT_CHALLENGE_REF` | Git SHA or tag of `BaseIntelligence/agent-challenge` (source + `docker/canonical/requirements.txt`) |
| `GOLDEN_ASSETS_REF` | Digest-pinned OCI ref, e.g. `ghcr.io/baseintelligence/agent-challenge-golden-assets@sha256:…` |

Never pin golden assets by floating tag alone. Never commit `golden/` or
`live-task-cache/` into this git tree.

## Local / CI build shape

```bash
# 1) Pull golden assets (after agent-challenge has published them)
oras pull "$GOLDEN_ASSETS_REF" -o /tmp/golden-assets

# 2) Checkout agent-challenge at the co-pinned SHA
git clone https://github.com/BaseIntelligence/agent-challenge.git /tmp/agent-challenge
git -C /tmp/agent-challenge checkout "$AGENT_CHALLENGE_REF"

# 3) Reproducible buildx (matches agent_challenge.canonical.build)
export SOURCE_DATE_EPOCH=1700000000
docker buildx build \
  --provenance=false --sbom=false \
  --build-arg SOURCE_DATE_EPOCH=$SOURCE_DATE_EPOCH \
  --build-context golden_assets=/tmp/golden-assets \
  --build-context agent_challenge=/tmp/agent-challenge \
  --output type=image,name=ghcr.io/baseintelligence/agent-challenge-canonical:local,push=false,rewrite-timestamp=true \
  -f Dockerfile .
```

Workflow: [`.github/workflows/publish-eval-image.yml`](../.github/workflows/publish-eval-image.yml).

## Package visibility

After the first successful GHCR push, set package
**agent-challenge-canonical** to **Public** so miners can pull by digest without
credentials. Ciphertext golden may appear in image layers (miner-visible by
design); the decryption key never ships in git or the image.

## ENTRYPOINT

Unchanged from agent-challenge canonical:

```text
["python", "-m", "agent_challenge.canonical.entrypoint"]
```
