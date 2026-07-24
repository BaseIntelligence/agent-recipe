# Vendored baseagent template

This directory holds a **snapshot** of the agent-challenge ZIP entrypoint from
upstream [BaseIntelligence/baseagent](https://github.com/BaseIntelligence/baseagent).

| File | Purpose |
| --- | --- |
| `agent.py` | Harbor-compatible `class Agent` entry (`import_path` → `agent:Agent`) |
| `UPSTREAM_COMMIT.txt` | Git SHA of the snapshot source |
| `UPSTREAM_URL.txt` | Canonical upstream URL |
| `SYNC.md` | How to refresh the snapshot |

Production policy from upstream tip: **refuse Base LLM gateway residue**; use
OpenRouter (miner key) on the scored path. Full agent runtime modules live in
upstream `src/` — develop there or vendor additional files deliberately when
packaging a ZIP.

See [docs/miner/README.md](../../docs/miner/README.md) for the A→Z miner path.
