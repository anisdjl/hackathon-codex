---
name: archon-graph
description: >-
  Chooses and implements Archon's workflow graph/router architecture (classify →
  dispatch → specialized handlers → merge). Use when an agent misroutes tools or
  APIs, is a mega-prompt monolith, or must handle distinct request types — not
  for unsupported claims (loop), pure instruction defects (prompt), or long goal
  drift (goal). Triggers on wrong tool, wrong API, tool-misrouting, graph.yaml,
  or demo/router-agent.
---

# Archon Graph — when and how

Teach the agent to pick **`graph`** only for path/dispatch failures, then implement Archon's canonical workflow from `src/archon/architectures/graph.yaml`.

**Runtime LLM:** Codex (`gpt-5.5`) implements the fix. Archon diagnose/recommend/contract/verify are deterministic and need **no** OpenRouter key. OpenRouter (`ARCHON_LIVE=1`) is an optional live classify toy only — see `docs/CODEX_NATIVE.md`.

## WHEN to choose Graph

Choose **`graph`** when the defect is the **wrong path**, not bad drafts on a fixed path:

| Signal | Example |
|--------|---------|
| Tool-misrouting | Weather question → calculator tool |
| Wrong API | Billing intent hits search API |
| Monolith mega-prompt | One catch-all prompt that “does everything” |
| Distinct request types | Weather / math / news need different handlers |
| Dispatch problems | Classifier missing; handlers share the same tools |

**Archon mapping:** `tool-misrouting`, `monolith-overload` → pattern **`graph`**.

Run (expect `pattern: graph`):

```bash
export PATH="$(cd "$(dirname "$0")/../.." 2>/dev/null; pwd)/.venv/bin:$PATH"  # or Archon repo .venv
archon recommend "uses the wrong API" --repo .
# or: "routes to the wrong tool" / "mega-prompt brittle across request types"
```

## WHEN NOT to choose Graph

| Prefer | When |
|--------|------|
| **`loop`** | Unsupported claims, citation hallucination, quality drift on a **fixed** path |
| **`prompt`** | Format / tone / “ignores instructions” — instruction defects only |
| **`goal`** | Long multi-step goal drift / loses track of the objective |
| **`mini-model`** | Narrow repetitive task + training data (hackathon: scaffold only) |

Do **not** graphwash a loop: boxes around draft→verify→retry with no real branches → use **`loop`**.

## Industry framing (honest citations)

Industry practice has shifted toward **graph / DAG / state-machine orchestration** for explicit routing (LangGraph et al. — “shaping the future of agents” orchestration runtime: https://docs.langchain.com/oss/python/langgraph/overview).

OpenClaw community sometimes frames orchestration as **a graph, not a list** (https://claw.mobile/blog/openclaw-agent-orchestration — community blog, not official manifesto). Official OpenClaw Lobster moves multi-step orchestration into a **typed runtime** (https://docs.openclaw.ai/tools/lobster).

Steinberger / OpenClaw public narrative is often **loop-first** (loop engineering). **Do not** claim OpenClaw said “graphs are the future” or “loops are yesterday” unless a primary source is verified — that slogan was **not found**. See `research/GRAPH_ARCHITECTURE_BRIEF.md`.

**Archon split:** `graph` for misrouting/monolith; `loop` for unsupported claims; `prompt` for instruction defects.

## WHAT to do once Graph is chosen

Follow the Archon loop — do not invent architecture:

```text
diagnose → recommend → contract → implement → verify → (iterate until green)
```

### 1. Confirm selection

```bash
archon diagnose "<problem>" --repo .
archon recommend "<problem>" --repo .   # must show pattern: graph
archon contract "<problem>" --repo .
```

### 2. Implement workflow nodes (from `graph.yaml`)

```text
request → classify → dispatch → handler → merge → final
```

| Node | Job |
|------|-----|
| `classify` | Intent / request type (structured labels) |
| `dispatch` | Bind handler + scoped tools/API |
| `handler` | Specialized worker (one tool set per type) |
| `merge` | Aggregate handler output into final answer |

### 3. Files to touch

Only `scope.allowed_files` from the contract (typically `src/*.py`, `tests/*.py`, `tests/archon/**`).

Demo terrain: `demo/router-agent/` (offline misrouting agent). Do **not** break `demo/research-agent/` (loop).

### 4. Acceptance criteria (contract defaults)

- **AC-1** `test_classifier_routes` — fixtures route to expected handler
- **AC-2** `test_correct_api_selected` — wrong-API path not selected
- **AC-3** existing suite still green
- **AC-4** no changes outside `allowed_files`

Stop: `maximum_iterations: 2`, fail-closed; evidence-coverage threshold is **0** for graph (routing, not citations).

### 5. Verify

```bash
archon verify archon_contract.json --repo .
```

Iterate until `verdict: pass`. Money-shot scripts from Archon root:

```bash
./scripts/demo-graph-codex.sh   # Codex-native (gpt-5.5, no OpenRouter)
./scripts/demo-graph.sh        # offline Plan B (reference fix, no Codex)
```

## Quick decision checklist

Use **graph** if ≥2 are true:

- [ ] Mentions wrong tool / wrong API / calls X instead of Y
- [ ] Mega-prompt brittle across intents
- [ ] ≥2 distinct request types with different tools
- [ ] Need pytest asserts on route fixtures

Reject **graph** if primary issue is citations → **loop**; format → **prompt**; goal loss → **goal**.

## Additional resources

- [reference.md](reference.md) — nodes/edges, demo layout, cite URLs
- Repo fiche: `src/archon/architectures/graph.yaml`
- Research: `research/GRAPH_ARCHITECTURE_BRIEF.md`
