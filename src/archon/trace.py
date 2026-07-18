"""Observable execution events for Archon's deterministic pipeline."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from archon.contract import build_contract, write_outputs
from archon.diagnose import diagnose
from archon.recommend import recommend_full
from archon.verify import run_verify


def stream_trace(
    text: str,
    *,
    repo: str | Path = ".",
    output_json: str | Path = "archon_contract.json",
    output_md: str | Path = "codex_prompt.md",
    verify: bool = True,
) -> Iterator[dict[str, Any]]:
    """Run Archon's real pipeline and yield small JSON-serializable events.

    These events expose observable work products and statuses only. They never
    expose hidden model reasoning because the pipeline is deterministic.
    """
    root = Path(repo).resolve()
    problem = text.strip()
    if not problem:
        raise ValueError("trace requires a non-empty problem statement")

    yield {
        "type": "run_started",
        "stage": "input",
        "status": "running",
        "problem": problem,
        "repo": str(root),
    }

    diagnosis = diagnose(problem, repo=str(root))
    yield {
        "type": "diagnosis_complete",
        "stage": "diagnose",
        "status": "complete",
        "failure_modes": diagnosis["failure_modes"],
        "note": diagnosis.get("note"),
    }

    decision = recommend_full(problem, repo=str(root))
    yield {
        "type": "recommendation_complete",
        "stage": "recommend",
        "status": "complete",
        "pattern": decision["pattern"],
        "scores": decision["_scores"],
        "selection_trace": decision["selection_trace"],
        "rejected_alternatives": decision["rejected_alternatives"],
    }

    contract = build_contract(problem, repo=str(root))
    yield {
        "type": "contract_built",
        "stage": "contract",
        "status": "complete",
        "pattern": contract["architecture"]["pattern"],
        "workflow": contract["workflow"],
        "acceptance_count": len(contract["acceptance"]),
        "stop": contract["stop"],
    }

    json_target = Path(output_json)
    prompt_target = Path(output_md)
    json_target.parent.mkdir(parents=True, exist_ok=True)
    prompt_target.parent.mkdir(parents=True, exist_ok=True)
    json_path, md_path = write_outputs(
        contract,
        output_json=str(json_target),
        output_md=str(prompt_target),
    )
    yield {
        "type": "artifacts_written",
        "stage": "contract",
        "status": "complete",
        "contract_path": json_path,
        "prompt_path": md_path,
    }

    if not verify:
        yield {"type": "run_complete", "stage": "complete", "status": "complete"}
        return

    yield {"type": "verification_started", "stage": "verify", "status": "running"}
    verdict = run_verify(json_path, repo=root)
    yield {
        "type": "verification_complete",
        "stage": "verify",
        "status": verdict["verdict"],
        "verdict": verdict,
    }
    yield {
        "type": "run_complete",
        "stage": "complete",
        "status": verdict["verdict"],
    }
