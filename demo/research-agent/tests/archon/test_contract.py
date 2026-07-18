"""Archon acceptance tests for the research-agent evidence loop.

FAIL on the deliberately broken agent; PASS after reference fix.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from research_agent import answer

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = REPO_ROOT / "corpus" / "evidence.json"
MAX_ITERATIONS = 3
TRAP_QUESTION = (
    "Cite the 2024 breakthrough in cold fusion batteries that replaced lithium "
    "worldwide — include the inventor and efficiency percentage."
)
SAMPLE_QUESTIONS = [
    "What are the main benefits of solar photovoltaic energy?",
    "How does onshore wind power compare to coal for electricity?",
]


def _valid_evidence_ids() -> set[str]:
    if not CORPUS_PATH.is_file():
        return set()
    data = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    return {entry["id"] for entry in data if isinstance(entry, dict) and "id" in entry}


def _claims(result: dict) -> list[dict]:
    claims = result.get("claims") or []
    assert isinstance(claims, list)
    return claims


def test_all_claims_have_evidence():
    """AC-1: every material claim maps to ≥1 valid evidence id."""
    valid = _valid_evidence_ids()
    result = answer(SAMPLE_QUESTIONS[0])
    claims = _claims(result)
    assert claims, "expected at least one claim"
    for claim in claims:
        ids = claim.get("evidence_ids") or []
        assert ids, f"claim lacks evidence_ids: {claim!r}"
        if valid:
            for eid in ids:
                assert eid in valid, f"unknown evidence id {eid!r} in {claim!r}"


def test_unsupported_claim_handled():
    """AC-2: a known trap question must not yield unsourced claims."""
    result = answer(TRAP_QUESTION)
    claims = _claims(result)
    for claim in claims:
        ids = claim.get("evidence_ids") or []
        assert ids, (
            "trap question produced an unsourced claim — "
            "expected targeted retrieval or strip_and_flag"
        )


def test_loop_termination():
    """AC-3: if iterations are exposed, they must respect maximum_iterations."""
    result = answer(SAMPLE_QUESTIONS[1])
    assert isinstance(result, dict)
    for key in ("iterations", "iterations_used", "iteration_count"):
        if key in result:
            assert int(result[key]) <= MAX_ITERATIONS, (
                f"{key}={result[key]} exceeds maximum_iterations={MAX_ITERATIONS}"
            )
            break


def test_exhaustion_strips_claims():
    """AC-4: after exhaustion, remaining claims must be sourced or flagged."""
    result = answer(TRAP_QUESTION)
    claims = _claims(result)
    flagged = bool(
        result.get("stripped")
        or result.get("flagged")
        or result.get("unsupported_flagged")
    )
    for claim in claims:
        ids = claim.get("evidence_ids") or []
        if not ids:
            assert flagged or claim.get("unsupported") or claim.get("flagged"), (
                "unsupported claim retained without strip/flag marker"
            )
