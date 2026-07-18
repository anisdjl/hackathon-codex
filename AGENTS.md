# AGENTS.md — Archon repo (Codex-native)

> Codex is the **only** runtime LLM for this repo. Use model **`gpt-5.5`** (ChatGPT auth).
> Do **not** use `gpt-5.6-sol` / `sol`. OpenRouter is optional and **not** required.

## PATH — use the real `archon` (REQUIRED)

```bash
export PATH="/Users/oscar/Downloads/archon/.venv/bin:$PATH"
# or from repo root:
export PATH="$(pwd)/.venv/bin:$PATH"
which archon   # MUST be .../archon/.venv/bin/archon
```

## Archon loop (mandatory for agent architecture fixes)

```text
diagnose → recommend → contract → implement → verify → (iterate until green)
```

Full template: `integration/AGENTS.md`.

| Demo | Problem | Expect pattern |
|------|---------|----------------|
| `demo/router-agent/` | wrong API / wrong tool / misrouting | **`graph`** |
| `demo/research-agent/` | unsupported claims / fake citations | **`loop`** |

## Codex-native graph demo

```bash
./scripts/demo-graph-codex.sh
# see docs/CODEX_NATIVE.md
```

Archon diagnose/recommend/contract/verify need **zero** LLM API keys.
