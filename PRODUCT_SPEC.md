# ARCHON — Product Spec (the full 100%)

> **One-liner:** Archon is an architecture copilot *for Codex*. When Codex is asked to build or fix an AI agent, it calls Archon to diagnose the failure mode, pick a proven architecture pattern, receive a machine-readable **Architecture Contract**, and — after implementing — get mechanically **verified** against that contract.
>
> The original `codex_prompt.md` was one rendered contract. This spec describes the machine that produces, delivers, and enforces them.

---

## 1. The problem Codex has

Codex is excellent at *writing code* but improvises when asked to make *agent-architecture decisions*:

- "My research agent hallucinates citations" → Codex patches prompts instead of adding an evidence-validation loop.
- "My agent picks the wrong tool" → Codex tweaks descriptions instead of introducing a router.
- "My agent loops forever / costs too much" → no stop-condition discipline.

The result: plausible diffs, unverifiable outcomes, and no guarantee the *shape* of the fix matches the *class* of the problem. Humans review architecture; Codex has no one to ask. **Archon is who Codex asks.**

## 2. The loop (core product)

```mermaid
flowchart LR
    A[User asks Codex:<br>'fix my agent'] --> B[Codex calls<br>archon.diagnose]
    B --> C[archon.recommend<br>pattern + tradeoffs]
    C --> D[archon.contract<br>JSON + rendered MD]
    D --> E[Codex implements<br>minimal change]
    E --> F[Codex calls<br>archon.verify]
    F -- fail: verdict lists<br>unmet criteria --> E
    F -- pass --> G[Codex reports:<br>diff + green verdict]
```

Every arrow is machine-to-machine. No human reads a contract; humans only see the final diff and the green verdict.

## 3. Components

### 3.1 Contract format (brick 1 — the frozen interface)

A contract is **JSON first** (`contract.json`, validated by `contracts/contract.schema.json`), with a deterministic markdown rendering for Codex's context window. Key sections (see `contracts/ARCHITECTURE_CONTRACT_V2.md` for the full v2):

- `problem` — normalized problem statement + detected failure modes
- `architecture` — pattern id, selection trace (which rules fired), rejected alternatives with reasons
- `scope` — files Codex may touch, files it must not, grounded by the repo analyzer
- `workflow` — required control-flow (mermaid + adjacency list, so it's parseable, not just drawable)
- `acceptance` — criteria as **executable check specs**, not prose
- `stop` — iteration caps, coverage thresholds, budget limits
- `report` — the exact JSON shape Codex must return when done

**Why JSON-first matters for the judges:** prose criteria are vibes; check specs are enforceable. This is the difference between a prompt template and a product.

### 3.2 Diagnosis engine (brick 2)

Input: free-text problem + optional repo path. Output: ranked failure modes with confidence.

Failure-mode taxonomy (v1):

| ID | Failure mode | Typical signal |
|----|--------------|----------------|
| `unsupported-claims` | Answers not grounded in evidence | "hallucinates", "wrong citations", "makes things up" |
| `tool-misrouting` | Wrong tool/skill selected | "uses the wrong API", "ignores the search tool" |
| `runaway-loop` | No stop discipline | "never finishes", "burns tokens", "infinite retries" |
| `context-loss` | State dropped across steps | "forgets earlier steps", "contradicts itself" |
| `monolith-overload` | One prompt doing too many jobs | "works for X breaks for Y", brittle mega-prompt |
| `no-escalation` | Fails silently instead of asking | "confidently wrong", "should have asked" |
| `quality-drift` | Output quality varies wildly | "sometimes great sometimes junk" |

Classification = keyword/heuristic rules **plus** one structured LLM call constrained to the taxonomy (never free-form). Deterministic rules take precedence; the LLM only breaks ties.

### 3.3 Pattern library (brick 3)

Each pattern is a YAML file — machine-readable, selection rules included:

| Pattern | Fixes | Sketch |
|---------|-------|--------|
| `evidence-validation-loop` | `unsupported-claims` | draft → extract claims → verify vs evidence → targeted retrieval → redraft |
| `router` | `tool-misrouting`, `monolith-overload` | classify request → dispatch to specialized handler |
| `prompt-chain` | `monolith-overload` | fixed sequence of narrow steps with checks between |
| `parallel-sectioning` | latency, `quality-drift` | independent subtasks fan-out, merge |
| `orchestrator-workers` | complex multi-file tasks | planner decomposes, workers execute, planner integrates |
| `evaluator-optimizer` | `quality-drift` | generate → score against rubric → revise until threshold |
| `guardrail-gate` | safety/format violations | hard validation gate before output leaves the system |
| `human-escalation` | `no-escalation` | confidence threshold → structured handoff instead of guessing |

`pattern.yaml` fields: `id`, `fixes: [failure_mode_ids]`, `workflow` (nodes + edges), `default_acceptance` (check spec templates), `default_stop`, `tradeoffs`, `anti_patterns` (when NOT to use it — judges love this).

### 3.4 Repo analyzer (brick 4)

Grounds the contract in reality: detects language/framework (raw OpenAI API, LangChain, etc.), entry points, test layout; resolves "probable files" into **actual existing paths** with line-count and role annotation. A contract that names real files is the difference between a plan and a guess.

### 3.5 MCP server (brick 5 — the "built for Codex" proof)

Four tools over stdio MCP, one-line install into Codex CLI:

```
archon.diagnose(problem: str, repo?: path)  -> {failure_modes: [...], confidence}
archon.recommend(diagnosis)                 -> {pattern, selection_trace, alternatives}
archon.contract(pattern, repo)              -> {contract_json, contract_md, contract_path}
archon.verify(contract_path, repo)          -> {verdict: pass|fail, per_criterion: [...], coverage}
```

Ships with a reference `AGENTS.md` snippet users drop into their repo:

> *"When a task involves designing or fixing an AI agent's behavior/architecture, call `archon.diagnose` before writing code, implement against the returned contract, and do not report success until `archon.verify` passes."*

**Fallback (decided at M1, not later):** plain CLI (`archon diagnose|recommend|contract|verify`) driven via the same AGENTS.md — Codex handles CLIs natively, so the demo survives any MCP friction.

### 3.6 Verification harness (brick 6 — the judge)

`archon.verify` reads the contract and mechanically checks:

1. **Executable criteria** — each acceptance entry compiles to a pytest test (generated into `tests/archon/`) or a script invocation; runs them, collects pass/fail.
2. **Coverage score** — for the flagship demo: fraction of extracted claims with supporting evidence (`>= 0.95` per stop condition).
3. **Scope integrity** — `git diff` confined to `scope.allowed_files`; any out-of-scope change = automatic fail.
4. **Stop-condition sanity** — iteration caps actually present in code paths (static grep-level check).

Output: verdict JSON, per-criterion, machine-readable — the same artifact Codex consumes to decide "retry or report done."

## 4. Demo scenario (the money shot)

Repo `demo/research-agent/`: a small, deliberately broken research agent (answers include unsupported claims; citations missing). Live flow:

1. User to Codex: *"My research agent makes things up. Fix it."*
2. Codex calls `archon.diagnose` → `unsupported-claims` (0.93).
3. `archon.recommend` → `evidence-validation-loop`, with `router` rejected ("problem is claim-level, not dispatch-level") shown in the selection trace.
4. `archon.contract` → contract v2 grounded in `src/research_agent.py`.
5. Codex implements. `archon.verify` → **fail** (coverage 0.71) → Codex iterates → **pass** (coverage 0.97, scope clean).
6. Final screen: green verdict JSON + minimal diff. Nothing in the loop was written or read by a human.

## 5. Non-goals (say them out loud)

- No web UI, no dashboard — humans are not the user, Codex is.
- Python-only targets for the hackathon.
- No persistence/accounts/telemetry.
- Archon does not write the fix — it decides, contracts, and verifies. Codex writes the fix. Clean separation is the pitch.

## 6. Tech choices

- Python 3.12, `uv` for env; MCP via the official python SDK; patterns/taxonomy in YAML; schema in JSON Schema draft 2020-12; pytest for generated checks.
- Repo layout:

```
archon/
├── AGENTS.md                  # instructions for Codex working ON this repo
├── MASTERPLAN.md
├── PRODUCT_SPEC.md
├── contracts/
│   ├── contract.schema.json   # FROZEN at M0
│   └── ARCHITECTURE_CONTRACT_V2.md
├── src/archon/
│   ├── diagnose.py
│   ├── patterns/*.yaml
│   ├── recommend.py
│   ├── repo_scan.py
│   ├── contract.py
│   ├── verify.py
│   └── mcp_server.py
├── demo/research-agent/
└── tests/
```
