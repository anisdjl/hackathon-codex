# AGENTS.md — Archon integration (MANDATORY)

> Drop this file at the root of any repo where Codex works on an AI agent.
> Demo copies: `demo/research-agent/AGENTS.md` (loop), `demo/router-agent/AGENTS.md` (graph).
>
> **Codex-native:** Codex is the only runtime LLM. Prefer model **`gpt-5.5`** (ChatGPT auth).
> Do **not** use `gpt-5.6-sol` / `sol`. Archon CLI needs **no** OpenRouter or LLM API key.
> OpenRouter is an optional live toy only — skip it for the Archon loop.

## CRITICAL — Architecture tasks MUST go through Archon

When a task involves **designing, fixing, or changing the behavior/architecture of an AI agent**
(hallucinations, made-up citations, unsupported claims, wrong tool choice, infinite loops,
inconsistent quality…), you MUST NOT invent an architecture yourself and MUST NOT start coding
before Archon returns a contract.

**Follow this exact loop, in order. Do not skip steps. Do not reorder steps.**

```text
diagnose → recommend → contract → implement → verify → (iterate until green)
```

### PATH — use the real `archon` (REQUIRED)

**First action in every shell:** put the Archon venv binary first on `PATH`:

```bash
export PATH="/Users/oscar/Downloads/archon/.venv/bin:$PATH"
# or, from the Archon repo root:
export PATH="$(cd ../.. && pwd)/.venv/bin:$PATH"
which archon   # MUST resolve to .../archon/.venv/bin/archon
archon --help  # must list: diagnose, recommend, contract, verify
```

- If `which archon` points at `/opt/anaconda3/bin/archon` or any other non-venv binary: **STOP**.
  Fix `PATH` (or call the absolute `.venv/bin/archon` path) before continuing.
- Ignore any stub named `integration/archon` — it must not shadow the venv CLI.
- If `archon` is missing after fixing PATH: **STOP** and tell the user. Do not improvise.

### Step 1 — Diagnose (REQUIRED, before any code change)

```bash
archon diagnose "<the user's problem statement>" --repo .
```

Read the JSON (`failure_modes`). Do not proceed until this command succeeds (exit 0).

### Step 2 — Recommend (REQUIRED, before any code change)

```bash
archon recommend "<the user's problem statement>" --repo .
```

Read the JSON. Note the chosen `pattern` (one of: `prompt`, `loop`, `goal`, `graph`, `mini-model`)
and the `selection_trace` / `rejected_alternatives`. For unsupported claims / made-up citations,
expect **`loop`**. For wrong tool / wrong API / misrouting, expect **`graph`**.
Do not invent a different architecture.

### Step 3 — Contract (REQUIRED, before any code change)

```bash
archon contract "<the user's problem statement>" --repo .
```

This writes `archon_contract.json` and `codex_prompt.md`. Read the **whole** contract.
Every section is binding: `scope.allowed_files`, `workflow`, `acceptance`, `stop`, `report_shape`.
Implement the workflow nodes the contract requires (e.g. evidence-validation **loop**), not a
prompt-only tweak when `pattern` is structural.

### Step 4 — Implement (ONLY after Steps 1–3)

Make the smallest change that satisfies the contract.
Touch ONLY the files listed in `scope.allowed_files`.
If a listed file does not exist yet and is required by the workflow, create it.

### Step 5 — Verify (REQUIRED after every implementation attempt)

```bash
archon verify archon_contract.json --repo .
```

- If `verdict` is `fail`: read `per_criterion`, fix unmet criteria, go back to Step 4.
- Repeat Step 4 → Step 5 until `verdict` is `pass` (exit 0).
- NEVER stop on a red verify. NEVER report success on a red verify.
- First verify on a broken agent often fails (e.g. coverage ~0.6) — that is expected; iterate.

### Step 6 — Report (ONLY after green verify)

Report completion using the JSON shape in the contract's `report_shape`
(`contract_id`, `changed_files`, `verify_verdict`, `measured_coverage`, `residual_risks`).

## Hard prohibitions

1. MUST NOT write or edit agent code before `archon diagnose`, `archon recommend`, and
   `archon contract` all succeed.
2. MUST NOT skip `archon recommend` — the architecture decision is the product.
3. MUST NOT report success while `archon verify` returns `fail` (exit code 1).
4. MUST NOT modify files outside `scope.allowed_files`.
5. MUST NOT remove or weaken generated tests under `tests/archon/`.
6. MUST NOT improvise architecture if `archon` is missing from PATH — stop and tell the user.
7. MUST NOT treat a prompt tweak alone as done when Archon selected a structural pattern
   (e.g. `loop` / evidence-validation-loop): implement the workflow nodes the contract requires.
8. MUST NOT use a stale global `archon` binary; only the repo `.venv/bin/archon` is valid.
