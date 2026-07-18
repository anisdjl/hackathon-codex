# Architecture Contract v2 — `evidence-validation-loop` (rendered)

> This file is the **v2 rewrite of the original `codex_prompt.md`**, in the format Archon emits.
> It is generated from `contract.json` — JSON is the source of truth, this markdown is the rendering
> injected into Codex's context. Codex must treat every section as binding.

```yaml
contract_id: arc-2026-0001
generated_by: archon 0.1.0
schema: contracts/contract.schema.json
```

You are implementing an Archon architecture contract. Do not start a broad redesign. Make the smallest change that satisfies every binding section below, then run the verification command and iterate until it passes.

## 1. Problem (normalized)

- **User statement:** "The research agent gives plausible answers but often includes unsupported claims and misses citations."
- **Diagnosed failure modes:** `unsupported-claims` (confidence 0.93), `no-escalation` (0.31, below threshold — ignored).

## 2. Architecture decision

- **Pattern:** `evidence-validation-loop`
- **Selection trace (rules that fired):**
  - `R-07`: statement matches "unsupported|hallucinat|citation" → failure mode `unsupported-claims`.
  - `R-21`: `unsupported-claims` at claim granularity → `evidence-validation-loop`.
- **Rejected alternatives:**
  - `evaluator-optimizer` — rejected: scores whole answers; the defect is per-claim, and whole-answer scoring lets individual unsupported claims survive.
  - `guardrail-gate` — rejected: a terminal gate can only block or pass; it cannot trigger targeted re-retrieval, so it converts hallucination into unavailability.

## 3. Scope (binding)

```yaml
allowed_files:
  - src/research_agent.py
  - src/evidence.py          # may create
  - tests/test_research_agent.py
  - tests/archon/**          # generated checks live here
forbidden:
  - "**"                     # everything else — any out-of-scope diff fails verification
```

## 4. Required workflow (binding control flow)

```mermaid
flowchart TD
    A[User request] --> B[Retrieve candidate evidence]
    B --> C[Generate draft answer]
    C --> D[Extract factual claims]
    D --> E[Verify each claim against evidence]
    E --> F{Coverage >= 0.95?}
    F -- "no, iter < 3" --> G[Targeted retrieval for uncovered claims]
    G --> C
    F -- "no, iter == 3" --> H[Strip unsupported claims, flag in output]
    F -- yes --> I[Final sourced answer]
```

```yaml
# machine form — verify checks these edges exist in the implementation
nodes: [request, retrieve, draft, extract_claims, verify_claims, coverage_gate, targeted_retrieval, strip_and_flag, final]
edges:
  - [request, retrieve]
  - [retrieve, draft]
  - [draft, extract_claims]
  - [extract_claims, verify_claims]
  - [verify_claims, coverage_gate]
  - [coverage_gate, targeted_retrieval]   # when coverage < threshold and iterations remain
  - [targeted_retrieval, draft]
  - [coverage_gate, strip_and_flag]       # when iterations exhausted
  - [coverage_gate, final]                # when coverage >= threshold
```

Note the branch the original prompt left undefined: **iteration exhaustion**. Claims still unsupported after `max_iterations` are removed and flagged — never silently kept.

## 5. Acceptance criteria (executable — prose is only commentary)

| ID | Check | Type |
|----|-------|------|
| AC-1 | Every material claim in the final answer maps to at least one evidence id | `pytest::test_all_claims_have_evidence` |
| AC-2 | An answer seeded with a known-unsupported claim triggers targeted retrieval or removal | `pytest::test_unsupported_claim_handled` |
| AC-3 | Loop terminates: coverage >= 0.95 exit AND hard cap at 3 iterations both reachable | `pytest::test_loop_termination` |
| AC-4 | Exhaustion path: after 3 failed iterations, unsupported claims are stripped and flagged | `pytest::test_exhaustion_strips_claims` |
| AC-5 | Behavior outside the research workflow unchanged | existing test suite still green |
| AC-6 | No changes outside `allowed_files` | `git diff` scope check (automatic) |

## 6. Stop conditions

```json
{
  "minimum_evidence_coverage": 0.95,
  "maximum_iterations": 3,
  "on_exhaustion": "strip_and_flag"
}
```

## 7. Verification (run this, iterate until pass)

```bash
archon verify contracts/arc-2026-0001.json --repo .
```

Verdict is JSON: overall `pass|fail`, per-criterion results, measured coverage, scope check. Do not report success while any criterion fails.

## 8. Completion report (required shape)

```json
{
  "contract_id": "arc-2026-0001",
  "changed_files": ["..."],
  "verify_verdict": "pass",
  "measured_coverage": 0.0,
  "iterations_used_in_tests": 0,
  "residual_risks": ["..."]
}
```

## 9. Implementation rules

- Modify only `allowed_files`; create `src/evidence.py` only if claim/evidence logic doesn't fit cleanly in `research_agent.py`.
- Preserve public signatures used outside the research path.
- No new dependencies without listing them in `residual_risks`.
- Stop as soon as `archon verify` passes — additional refactoring is out of contract.
