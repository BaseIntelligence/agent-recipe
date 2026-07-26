# syntax=docker/dockerfile:1
#
# Measured agent-challenge eval / orchestrator image.
# Owned by agent-recipe (D7). Built reproducibly; published as
#   ghcr.io/baseintelligence/agent-challenge-canonical
#
# Golden + live-task-cache are NEVER taken from this git tree. They arrive only
# via BuildKit named context `golden_assets` (ORAS pull of
# ghcr.io/baseintelligence/agent-challenge-golden-assets@sha256:… per T0 §5).
#
# agent_challenge package source arrives via named context `agent_challenge`
# (git SHA checkout co-pinned with GOLDEN_ASSETS_REF).
#
# Reproducibility (match agent_challenge.canonical.build):
#   SOURCE_DATE_EPOCH=1700000000 docker buildx build \
#     --build-arg SOURCE_DATE_EPOCH=$SOURCE_DATE_EPOCH \
#     --provenance=false --sbom=false \
#     --build-context golden_assets=/path/to/pulled-assets \
#     --build-context agent_challenge=/path/to/agent-challenge@SHA \
#     --output type=image,name=ghcr.io/baseintelligence/agent-challenge-canonical:TAG,push=true,rewrite-timestamp=true \
#     -f Dockerfile .
#
# No secrets: ciphertext golden only; CHALLENGE_GOLDEN_KEY_FILE never baked.

ARG BASE_IMAGE=python:3.12-slim@sha256:423ed6ab25b1921a477529254bfeeabf5855151dc2c3141699a1bfc852199fbf
FROM ${BASE_IMAGE}

# Declared so BuildKit normalises layer timestamps (rewrite-timestamp).
ARG SOURCE_DATE_EPOCH

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

# Locked + hashed runtime deps from the co-pinned agent-challenge tree.
COPY --from=agent_challenge docker/canonical/requirements.txt /app/canonical-requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-compile --require-hashes --requirement /app/canonical-requirements.txt

COPY --from=agent_challenge pyproject.toml uv.lock README.md /app/
COPY --from=agent_challenge src /app/src

# Golden assets from ORAS-pulled build-context only (T0 §5.4).
COPY --from=golden_assets golden/dataset-digest.json \
                          golden/live-registry-refs.json \
                          golden/tbench-2.1-oracle.json.enc \
     /opt/agent-challenge/golden/
RUN ln -sfn /opt/agent-challenge/golden /app/golden
COPY --from=golden_assets docker/canonical/live-task-cache/ \
     /opt/agent-challenge/task-cache/

ENTRYPOINT ["python", "-m", "agent_challenge.canonical.entrypoint"]
CMD ["--help"]
