# Codex-native Archon demo (no OpenRouter)

**Codex is the only LLM.** Archon is a deterministic CLI. No OpenRouter key, no cloud LLM API for diagnose / recommend / contract / verify.

## Roles

| Piece | Role |
|-------|------|
| **Codex** (`gpt-5.5`, ChatGPT account) | Reads `AGENTS.md`, runs `archon`, implements the fix |
| **Archon CLI** (`.venv/bin/archon`) | Offline diagnose → recommend → contract → verify (no network) |
| **OpenRouter** | Optional live toy only — **not** required for hackathon or this demo |

Do **not** use model `gpt-5.6-sol` / `sol` with a ChatGPT Codex login — accounts reject it. Use **`gpt-5.5`**.

## Prerequisites

```bash
cd /Users/oscar/Downloads/archon
python3.12 -m venv .venv
.venv/bin/pip install -e .
# Codex CLI on PATH, logged in (ChatGPT)
codex --version
```

## Graph demo — one command

```bash
./scripts/demo-graph-codex.sh
```

What it does:

1. Prefers `.venv/bin` on `PATH`
2. Resets `demo/router-agent` to the **broken** baseline
3. Runs Codex (`gpt-5.5`) with the Archon loop from `AGENTS.md`
4. Runs `archon verify` and prints the verdict

## Manual equivalent

```bash
export PATH="$(pwd)/.venv/bin:$PATH"
./scripts/apply_reference_fix_graph.sh --revert   # broken baseline

codex exec --ephemeral --dangerously-bypass-approvals-and-sandbox \
  -m gpt-5.5 \
  -C demo/router-agent \
  "My router agent uses the wrong API and routes to the wrong tool for weather and news. Fix it using the Archon loop in AGENTS.md."

archon verify demo/router-agent/archon_contract.json --repo demo/router-agent
```

Flags match proven autonomous runs (`logs/codex_autonomous_run*.log`): `--ephemeral` + `--dangerously-bypass-approvals-and-sandbox` (Codex CLI 0.144.x; `--full-auto` is absent).

## What Archon needs (zero LLM API)

| Command | Network / API key? |
|---------|-------------------|
| `archon diagnose` | No |
| `archon recommend` | No |
| `archon contract` | No |
| `archon verify` | No (offline pytest + scope) |

For this router demo, expect Archon pattern **`graph`** (tool misrouting / wrong API).

## OpenRouter (optional, skip for Codex path)

Live classify via OpenRouter is a separate toy (`ARCHON_LIVE=1`, `scripts/run_graph_live.sh`). Leave it unset for the Codex-native graph demo.

## Loop demo (research-agent)

Same idea, different failure mode → expect pattern **`loop`**:

```bash
export PATH="$(pwd)/.venv/bin:$PATH"
codex exec --ephemeral --dangerously-bypass-approvals-and-sandbox \
  -m gpt-5.5 \
  -C demo/research-agent \
  "My research agent makes up unsupported claims. Fix it. Follow AGENTS.md Archon loop exactly."
```

See also README § Autonomous Codex loop.
