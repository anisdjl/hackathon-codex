---
name: archon-agent-architecture
description: Diagnose, recommend, contract, and verify AI agent architecture changes through the local Archon CLI. Use when Codex needs to fix or review an agent that hallucinates unsupported claims, chooses the wrong tool or API, loses multi-step goals, needs an architecture contract, or must verify an implementation against Archon acceptance criteria. Always use the repo-local Archon binary at /Users/oscar/Downloads/archon/.venv/bin/archon, not external LLM APIs or stale global binaries.
---

# Archon Agent Architecture

Use this skill to make Archon the architecture inspector Codex consults before changing agent behavior. Archon itself is deterministic and offline; Codex remains the only LLM runtime.

## Required Binary

Before any Archon command, ensure the local repository venv is first on `PATH`:

```bash
export PATH="/Users/oscar/Downloads/archon/.venv/bin:$PATH"
which archon
```

`which archon` must print exactly:

```text
/Users/oscar/Downloads/archon/.venv/bin/archon
```

If it does not, stop and fix the local venv/PATH. Do not use `/opt/anaconda3/bin/archon`, OpenRouter, or any external model API for Archon diagnose/recommend/contract/verify.

For a stricter wrapper, call:

```bash
bash /Users/oscar/Downloads/archon/codex-skills/archon-agent-architecture/scripts/archon-tool.sh --help
```

## Workflow

Run the Archon loop before editing agent code:

```text
diagnose -> recommend -> contract -> implement -> verify -> iterate until pass
```

1. Diagnose the problem:

```bash
archon diagnose "<user problem statement>" --repo <target-agent-repo>
```

2. Select the architecture:

```bash
archon recommend "<user problem statement>" --repo <target-agent-repo>
```

Use the returned `pattern`, `selection_trace`, and `rejected_alternatives`. Do not override Archon's decision by intuition.

3. Generate the contract and Codex prompt:

```bash
archon contract "<user problem statement>" --repo <target-agent-repo>
```

Read the full `archon_contract.json` and `codex_prompt.md` in the target repo. Treat `scope.allowed_files`, `workflow`, `acceptance`, `stop`, and `report_shape` as binding.

4. Implement the smallest change satisfying the contract. Touch only files allowed by the contract.

5. Verify:

```bash
archon verify archon_contract.json --repo <target-agent-repo>
```

If verification fails, inspect `per_criterion`, fix the implementation, and rerun verify. Do not report success on a red Archon verdict.

## Pattern Cues

- `prompt`: format, tone, instruction ordering, or pure prompt defects.
- `loop`: unsupported claims, fake citations, output quality drift on a fixed path.
- `goal`: multi-step goal drift or lost objectives.
- `graph`: wrong tool/API, routing mistakes, monolithic agent handling distinct request types.
- `mini-model`: narrow repetitive behavior with example data; scaffold only unless the user explicitly asks for training.

## Wrapper

Use `scripts/archon-tool.sh` when PATH correctness matters more than brevity:

```bash
bash /Users/oscar/Downloads/archon/codex-skills/archon-agent-architecture/scripts/archon-tool.sh recommend "uses the wrong API" --repo .
```

The wrapper prepends `/Users/oscar/Downloads/archon/.venv/bin`, checks `which archon`, and then executes the same local CLI.
