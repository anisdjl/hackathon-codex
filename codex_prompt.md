# Codex Implementation Prompt

You are implementing an Architecture Copilot recommendation. Do not start from a broad redesign. Make the smallest code change that satisfies the architecture contract below.

## User Problem

The research agent gives plausible answers but often includes unsupported claims and misses citations.

## Selected Architecture

Architecture: `loop`

Pattern: `evidence-validation loop`

Reason:

Selected loop because the problem points to claim-level evidence is missing or weak. The recommended pattern is an evidence-validation loop.

## Probable Files To Inspect First

- `src/research_agent.py`
- `README.md`
- `tests/test_research_agent.py`

## Required Workflow

```mermaid
flowchart TD
    A[User request] --> B[Retrieve candidate evidence]
    B --> C[Generate draft answer]
    C --> D[Extract factual claims]
    D --> E[Verify each claim against evidence]
    E --> F{Evidence coverage sufficient?}
    F -- No --> G[Targeted retrieval for missing evidence]
    G --> C
    F -- Yes --> H[Final sourced answer]
```

## Acceptance Criteria

- Every material factual claim is checked against provided evidence.
- Unsupported claims trigger targeted retrieval or removal.
- The loop stops after coverage is sufficient or the maximum iteration count is reached.
- Existing behavior outside the research workflow remains unchanged.

## Stop Condition

```json
{
  "minimum_evidence_coverage": 0.95,
  "maximum_iterations": 3
}
```

## Implementation Rules

- Modify only the files required for this workflow.
- Preserve existing public behavior outside the affected path.
- Add focused tests or a reproducible validation script.
- Stop once the acceptance criteria pass.
- Report changed files, validation commands, and any residual risks.