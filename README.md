# ARCHON — the prompt engineer Codex consults

## The problem

Codex writes code well, but when asked to fix an AI agent it improvises: wrong diagnosis, fuzzy work prompt, no mechanical check.
Nobody forces a real architecture decision before the first edit.
Archon is the specialist Codex must consult — diagnose → decide → emit the perfect prompt → verify.

## What Archon is

**Archon = the prompt engineer Codex consults.**

It is not a human-facing chat UI. It is a machine-to-machine CLI that:

1. **Diagnoses** failure modes from a problem statement (regex, offline, deterministic).
2. **Decides one architecture among five** (the decision branch) with an explicit rejection trace.
3. **Writes the perfect prompt** — `codex_prompt.md` + twin `archon_contract.json` (scope, workflow, acceptance, stop).
4. **Verifies** Codex’s implementation: tests + scope + evidence coverage. Red → iterate. Green → report.

## Five architectures

| ID | Architecture | When Archon chooses it |
|----|--------------|------------------------|
| `prompt` | Pure re-prompt — rewrite system/task instructions only | Defect fixable by instructions alone (format, tone, missing constraint, ambiguous order) |
| `loop` | Iterative validation loop — draft → verify → retry | Output must be checked/corrected at runtime (unsupported claims, unstable quality) |
| `goal` | Goal decomposition — planner → subgoals → execute → reassess | Multi-step tasks where the agent loses track or forgets the goal |
| `graph` | Workflow graph — specialized nodes + routing (router/DAG) | Distinct request types, tool misrouting, mega-prompt that does everything |
| `mini-model` | Specialized mini-models — scaffold a fine-tune pipeline (no training in-hackathon) | Narrow repetitive task where a general LLM is unreliable/expensive **and** example data exists |

Demo money shot: unsupported claims → decision **`loop`** (`prompt` / `graph` rejected in the trace) → perfect prompt → Codex implements → verify red → iterate → green.

## The loop

```text
User → Codex → archon diagnose    (what is broken?)
            → archon recommend   (DECISION: 1 of 5 architectures)
            → archon contract    (PERFECT PROMPT: codex_prompt.md + archon_contract.json)
            → Codex executes the prompt
            → archon verify      (inspector: tests + scope + coverage)
                 ├─ fail → Codex iterates
                 └─ pass → Codex reports green verdict
```

```mermaid
flowchart LR
    A[User: fix my agent] --> B[Codex]
    B --> C[archon diagnose]
    C --> D[archon recommend]
    D --> E[archon contract]
    E --> F[Codex implements]
    F --> G[archon verify]
    G -->|fail| F
    G -->|pass| H[Green verdict JSON]
```

Every arrow is machine-to-machine. Humans watch the green light — they do not author the prompt or inspect criteria by hand.

## Triple-decision capture (decision branch proof)

Captured with **`.venv/bin/archon` only** (never bare `archon` — `/opt/anaconda3/bin/archon` is a stale 3-pattern install).

```bash
.venv/bin/archon recommend "makes up citations"
.venv/bin/archon recommend "uses the wrong API"
.venv/bin/archon recommend "ignores my formatting instructions"
```

| Input | Chosen `pattern` |
|-------|------------------|
| `makes up citations` | `loop` |
| `uses the wrong API` | `graph` |
| `ignores my formatting instructions` | `prompt` |

### 1) `makes up citations` → `loop`

```json
{
  "pattern": "loop",
  "selection_trace": [
    "R-10: `unsupported-claims` confidence 0.9 adds to `loop` (fixes).",
    "R-91: winner `loop` score=0.90 (tie-break order prompt < loop < graph < goal < mini-model)."
  ],
  "rejected_alternatives": [
    {
      "pattern": "prompt",
      "reason": "score=0.00; not for unsupported claims needing evidence loops, tool misrouting, or multi-step goal loss"
    },
    {
      "pattern": "goal",
      "reason": "score=0.00; not for single-turn format fixes (prompt) or tool dispatch errors (graph)"
    },
    {
      "pattern": "graph",
      "reason": "score=0.00; not for citation hallucination (loop) or pure instruction/format defects (prompt)"
    },
    {
      "pattern": "mini-model",
      "reason": "score=0.00; not for one-off instruction fixes, evidence loops, or tool routing — scaffold only, do not train during the hackathon"
    }
  ]
}
```

### 2) `uses the wrong API` → `graph`

```json
{
  "pattern": "graph",
  "selection_trace": [
    "R-10: `tool-misrouting` confidence 0.7 adds to `graph` (fixes).",
    "R-91: winner `graph` score=0.70 (tie-break order prompt < loop < graph < goal < mini-model)."
  ],
  "rejected_alternatives": [
    {
      "pattern": "prompt",
      "reason": "score=0.00; not for unsupported claims needing evidence loops, tool misrouting, or multi-step goal loss"
    },
    {
      "pattern": "loop",
      "reason": "score=0.00; not for dispatch-level errors (graph) nor instruction-level defects (prompt)"
    },
    {
      "pattern": "goal",
      "reason": "score=0.00; not for single-turn format fixes (prompt) or tool dispatch errors (graph)"
    },
    {
      "pattern": "mini-model",
      "reason": "score=0.00; not for one-off instruction fixes, evidence loops, or tool routing — scaffold only, do not train during the hackathon"
    }
  ]
}
```

### 3) `ignores my formatting instructions` → `prompt`

```json
{
  "pattern": "prompt",
  "selection_trace": [
    "R-00: low-confidence default — using `unsupported-claims`.",
    "R-10: `unsupported-claims` confidence 0.4 adds to `loop` (fixes).",
    "R-01: instruction-level signals (2 hit(s)) bonus +1.0 → `prompt` (priority: no structural failure mode).",
    "R-91: winner `prompt` score=1.00 (tie-break order prompt < loop < graph < goal < mini-model)."
  ],
  "rejected_alternatives": [
    {
      "pattern": "loop",
      "reason": "score=0.40; not for dispatch-level errors (graph) nor instruction-level defects (prompt)"
    },
    {
      "pattern": "goal",
      "reason": "score=0.00; not for single-turn format fixes (prompt) or tool dispatch errors (graph)"
    },
    {
      "pattern": "graph",
      "reason": "score=0.00; not for citation hallucination (loop) or pure instruction/format defects (prompt)"
    },
    {
      "pattern": "mini-model",
      "reason": "score=0.00; not for one-off instruction fixes, evidence loops, or tool routing — scaffold only, do not train during the hackathon"
    }
  ]
}
```

## Verify capture (broken vs reference-fix)

Always use `.venv/bin/archon`. Reproduce:

```bash
# Broken baseline (main) — expect fail / exit 1
.venv/bin/archon verify demo/research-agent/archon_contract.json --repo demo/research-agent

# Reference fix — expect pass / exit 0
./scripts/apply_reference_fix.sh
.venv/bin/archon verify demo/research-agent/archon_contract.json --repo demo/research-agent
./scripts/apply_reference_fix.sh --revert   # leave broken on main
```

### Broken agent — `verdict: fail`, `measured_coverage: 0.6`, exit `1`

```json
{
  "verdict": "fail",
  "measured_coverage": 0.6
}
```

### Reference-fix — `verdict: pass`, `measured_coverage: 1.0`, exit `0`

```json
{
  "verdict": "pass",
  "measured_coverage": 1.0,
  "per_criterion": [
    {"id": "AC-1", "result": "pass"},
    {"id": "AC-2", "result": "pass"},
    {"id": "AC-3", "result": "pass"},
    {"id": "AC-4", "result": "pass"},
    {"id": "AC-5", "result": "pass"},
    {"id": "AC-6", "result": "pass"}
  ],
  "scope_check": {
    "result": "pass",
    "detail": "all changes within allowed_files"
  }
}
```

## Install

Requires **Python 3.12+**.

**Always call `.venv/bin/archon`.** Never bare `archon` — a global binary (e.g. `/opt/anaconda3/bin/archon`) may be a stale 3-pattern install.

```bash
cd /path/to/archon
python3.12 -m venv .venv
.venv/bin/pip install -e .

# Smoke (venv binary only)
.venv/bin/archon diagnose "makes up unsupported claims"
.venv/bin/archon recommend "makes up citations"
```

Drop Archon instructions into any agent repo Codex will edit:

```bash
cp integration/AGENTS.md path/to/your-agent/AGENTS.md
```

The demo already includes a copy at `demo/research-agent/AGENTS.md`.

### Codex tool mode (MCP)

Archon can also be exposed to Codex as a local stdio MCP server. This makes the
four Archon operations available as tools (`archon_diagnose`,
`archon_recommend`, `archon_contract`, `archon_verify`) while keeping Archon
deterministic and local. See [`docs/CODEX_MCP.md`](docs/CODEX_MCP.md).

### Live execution monitor

Archon can stream its observable pipeline events to a local graph: diagnosis,
five-way architecture decision, generated workflow nodes, contract artifacts,
and the mechanical verification verdict.

```bash
uv sync
uv run archon monitor --repo demo/research-agent
```

Open `http://127.0.0.1:8765`, enter a problem, and run the trace. The monitor
shows real Archon events; the short pacing delay is visual only. Codex's edits
remain an external handoff until Codex itself emits progress events.

For terminal integrations, the same data is available as JSON Lines:

```bash
uv run archon trace "My research agent makes up citations" --repo demo/research-agent
```

## Codex-native (no OpenRouter)

**Codex is the only LLM.** Archon diagnose / recommend / contract / verify need **zero** API keys (deterministic, offline). OpenRouter is an optional live toy — not required for the hackathon or Codex demos. Use model **`gpt-5.5`** (not `sol`). Full guide: [`docs/CODEX_NATIVE.md`](docs/CODEX_NATIVE.md).

```bash
./scripts/demo-graph-codex.sh    # graph: broken router → Codex → archon verify
```

## One-command demo

```bash
./scripts/demo-graph-codex.sh  # Codex-native graph (gpt-5.5, no OpenRouter)
./demo-plan-b.sh               # Plan B money shot (<30s, no Codex) — preferred for jury video
./demo.sh --plan-b             # same as demo-plan-b.sh
./demo.sh                      # try Codex if on PATH; else Plan B fallback
./scripts/demo-graph.sh        # graph Plan B (reference fix, offline)
```

Scripts prepend `${ROOT}/.venv/bin` to `PATH` and always invoke `${ROOT}/.venv/bin/archon` (creates/installs the venv if missing). Never bare `archon` — a stale global install may shadow the repo CLI.

| Env / flag | Effect |
|------------|--------|
| `./demo-plan-b.sh` | Full money shot without Codex (reset → Archon → RED → reference-fix → GREEN → revert) |
| `--plan-b` / `ARCHON_FORCE_PLAN_B=1` / `ARCHON_SKIP_CODEX=1` | Delegate to `demo-plan-b.sh` |
| `--keep-fixed` | After Plan B green, leave reference-fix applied (default: revert to broken) |
| `ARCHON_CODEX_TIMEOUT=300` | Soft timeout (seconds) for `codex exec` (default: 300) |

### Autonomous Codex loop (proven)

**Status:** `HACKATHON_REPORT.json` → `"codex_loop_status": "autonomous"`.

Two consecutive verify-green runs with model **`gpt-5.5`** (ChatGPT auth; config was
`gpt-5.6-sol`, which ChatGPT accounts reject). Reset broken agent between runs.
Evidence: `logs/codex_autonomous_run1.log`, `logs/codex_autonomous_run2.log`,
`logs/verify_after_autonomous_run1.json`, `logs/verify_after_autonomous_run2.json`.

```bash
export PATH="$(pwd)/.venv/bin:$PATH"
# ~/.codex/config.toml → model = "gpt-5.5"
codex exec --ephemeral --dangerously-bypass-approvals-and-sandbox -m gpt-5.5 \
  -C demo/research-agent \
  "My research agent makes up unsupported claims. Fix it. Follow AGENTS.md Archon loop exactly."
```

### Plan B — jury money shot (<30s, no Codex)

Fallback if Codex is unavailable: same Archon money shot without an autonomous agent.

**Video (one command):**

```bash
./demo-plan-b.sh
# or: ./demo.sh --plan-b
# or: ARCHON_FORCE_PLAN_B=1 ./demo.sh
```

What the jury should see:

1. Reset broken agent under `demo/research-agent/`
2. `PATH` prefers `.venv/bin`
3. `.venv/bin/archon diagnose/recommend/contract` on *"makes up unsupported claims"*
4. Recommend chooses **`loop`**; **`prompt`** and **`graph`** appear in `rejected_alternatives`
5. `.venv/bin/archon verify` → **RED** on broken
6. `./scripts/apply_reference_fix.sh`
7. `.venv/bin/archon verify` → **GREEN** JSON + path to `demo/research-agent/codex_prompt.md`
8. Revert to broken (or `./demo-plan-b.sh --keep-fixed`)

**Manual equivalent (same CLI):**

```bash
export PATH="$(pwd)/.venv/bin:$PATH"
./scripts/apply_reference_fix.sh --revert
.venv/bin/archon diagnose  "My research agent makes up unsupported claims. Fix it." --repo demo/research-agent
.venv/bin/archon recommend "My research agent makes up unsupported claims. Fix it." --repo demo/research-agent   # → loop; prompt/graph rejected
.venv/bin/archon contract  "My research agent makes up unsupported claims. Fix it." --repo demo/research-agent
.venv/bin/archon verify demo/research-agent/archon_contract.json --repo demo/research-agent   # RED / fail
./scripts/apply_reference_fix.sh
.venv/bin/archon verify demo/research-agent/archon_contract.json --repo demo/research-agent   # GREEN / pass
# perfect prompt: demo/research-agent/codex_prompt.md
./scripts/apply_reference_fix.sh --revert
```

`integration/AGENTS.md` (copied into `demo/research-agent/`) still mandates
diagnose → recommend → contract → implement → verify → iterate for when Codex auth/models work.

## Golden Rule compliance

**Built for Codex, not humans.**

- Contracts / perfect prompts are JSON + markdown produced by `archon contract` — not hand-authored for the agent to proceed.
- Codex consumes the contract and edits only `scope.allowed_files`.
- `archon verify` is the sole judge: exit `0` / `1`, per-criterion JSON. Success is never declared on a red verdict.
- Demo corpus is fully offline and deterministic (no API keys, no network).

Archon decides and verifies. Codex writes the fix. Humans watch the green light.

## Optional: live OpenRouter LLM (not needed for Codex)

**Skip this for the Codex-native path** — see [`docs/CODEX_NATIVE.md`](docs/CODEX_NATIVE.md). Offline demos stay network-free so `archon verify` stays deterministic. OpenRouter is only an optional live toy for real LLM classify/dispatch demos.

```bash
cp .env.example .env   # then set OPENROUTER_API_KEY
./scripts/openrouter_smoke.sh
# or: .venv/bin/python -m archon.llm_openrouter "ping"

ARCHON_LIVE=1 ./scripts/run_graph_live.sh
```

| Piece | Role |
|-------|------|
| `.env` / `.env.example` | Local key + model (`OPENROUTER_*`). `.env` is gitignored — never commit keys. |
| `src/archon/llm_openrouter.py` | Thin stdlib client + smoke CLI |
| `demo/router-agent/src/router_agent_live.py` | Live classify via OpenRouter; local fake tools still handle |
| `scripts/run_graph_live.sh` | Loads `.env`, sets `ARCHON_LIVE=1`, runs sample queries |

**Security:** If an API key was ever pasted into chat, rotate it on the OpenRouter dashboard. Never print the full key in logs or commit it.

## Limits

| Limit | Notes |
|-------|-------|
| Codex loop | **`autonomous`** in `HACKATHON_REPORT.json` — 2 consecutive green runs with `gpt-5.5`. |
| Plan B | Jury path: `./demo-plan-b.sh` (or `./demo.sh --plan-b`). Applies `research_agent_fixed.py` via `scripts/apply_reference_fix.sh`. Documented fallback — not a silent cheat. |
| `mini-model` | Decision + perfect prompt only; scaffolds a fine-tune pipeline — **does not train** during the hackathon. |
| CLI-only | No UI; MCP is stretch (cut unless finished early). |
| Frozen schema | `contracts/contract.schema.json` is frozen — do not modify. |
| Determinism | Keyword diagnose + scored recommend; not an LLM judge. Offline demos never call OpenRouter. |
| Live LLM | Optional only (`ARCHON_LIVE=1` / `scripts/run_graph_live.sh`). Requires `.env` key. |

## CLI cheat sheet

```bash
.venv/bin/archon diagnose "My research agent makes up unsupported claims." --repo demo/research-agent
.venv/bin/archon recommend "My research agent makes up unsupported claims." --repo demo/research-agent
.venv/bin/archon contract "My research agent makes up unsupported claims." --repo demo/research-agent
.venv/bin/archon verify demo/research-agent/archon_contract.json --repo demo/research-agent
```

## Repo map

```
.
├── MASTERPROMPTE.md          # build contract (phases, DoD)
├── README.md                 # this file
├── AGENTS.md                 # Codex-native repo instructions (gpt-5.5)
├── docs/CODEX_NATIVE.md      # Codex path without OpenRouter
├── HACKATHON_REPORT.json     # jury report template
├── demo.sh                   # one-command demo (Codex or Plan B)
├── demo-plan-b.sh            # Plan B money shot (<30s, no Codex)
├── scripts/demo-graph-codex.sh  # graph via Codex (gpt-5.5)
├── scripts/demo-graph.sh     # graph Plan B (offline)
├── contracts/                # frozen schema + sample contract markdown
├── integration/AGENTS.md     # Codex must follow the Archon loop
├── src/archon/               # diagnose / recommend / contract / verify
├── demo/research-agent/      # offline broken agent (loop case)
└── demo/router-agent/        # offline broken router (graph case)
```
