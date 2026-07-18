# Codex paste prompts — Graph + Archon (router-agent)

Ready-to-paste prompts so Codex runs the full Archon loop on the **broken**
router agent and lands on pattern **`graph`**.

Prerequisites: ChatGPT-authenticated Codex CLI, repo venv installed
(`pip install -e .`), model **`gpt-5.5`** (not `gpt-5.6-sol`).

## Shell preamble (run BEFORE either prompt)

```bash
cd /Users/oscar/Downloads/archon
export PATH="$PWD/.venv/bin:$PATH"
which archon   # MUST be .../archon/.venv/bin/archon
./scripts/apply_reference_fix_graph.sh --revert
```

Optional offline red→green proof (no Codex, <30s):

```bash
./scripts/demo-graph.sh
```

---

## A) One-liner for `codex exec` (from repo root, PATH already set)

```bash
codex exec --ephemeral --dangerously-bypass-approvals-and-sandbox -m gpt-5.5 -C demo/router-agent 'My router agent uses the wrong API and routes to the wrong tool for weather and news. Use ONLY the Archon CLI already on PATH (which archon must be .venv/bin/archon). Follow diagnose → recommend → contract → implement → verify exactly. Expect architecture pattern graph (NOT loop). Fix tool-misrouting with classify→dispatch→specialized handlers→merge. Stay inside the contract allowed_files. Iterate until archon verify archon_contract.json --repo . prints JSON verdict pass. End by printing the full verify JSON.'
```

One-shot script (same path):

```bash
./scripts/demo-graph-codex.sh
```

---

## B) Interactive prompt (paste into `codex` TUI)

```bash
cd /Users/oscar/Downloads/archon
export PATH="$PWD/.venv/bin:$PATH"
./scripts/apply_reference_fix_graph.sh --revert
cd demo/router-agent
codex
```

Then paste:

```text
My router agent uses the wrong API and routes to the wrong tool for weather and news.

Hard requirements:
1. Use ONLY the Archon CLI already on PATH (`which archon` must resolve to this repo's `.venv/bin/archon`). Do not invent another archon binary.
2. Follow the Archon loop exactly: diagnose → recommend → contract → implement → verify. Iterate until green.
3. Expect architecture pattern **graph** (tool-misrouting / wrong-tool / wrong-API). Do NOT choose loop, prompt, goal, or mini-model.
4. Implement classify → dispatch → specialized handlers → merge so weather/news/math hit the correct tool/API.
5. Respect the contract `allowed_files` scope. Smallest change that satisfies the contract.
6. Stop only when `archon verify archon_contract.json --repo .` returns JSON `"verdict": "pass"`.
7. Show the full verify JSON verdict at the end (overall verdict + per_criterion + scope_check).

Start now with `archon diagnose` on the problem statement above.
```

---

## How to watch it live

| Mode | What you see |
|------|----------------|
| **`codex` TUI** (prompt B) | Live tool calls, Archon JSON, file edits, verify output in the interactive session. Best for demos. |
| **`codex exec`** (prompt A / `demo-graph-codex.sh`) | Autonomous stream in the terminal; exits when done. Re-check with `archon verify demo/router-agent/archon_contract.json --repo demo/router-agent`. |

See also: `docs/CODEX_NATIVE.md`, `./scripts/demo-graph.sh` (offline), `./scripts/demo-graph-codex.sh` (Codex).
