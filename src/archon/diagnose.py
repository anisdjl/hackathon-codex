"""Keyword-based failure-mode diagnosis (no LLM)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# (failure_mode_id, list of case-insensitive regex patterns)
_RULES: list[tuple[str, list[str]]] = [
    (
        "unsupported-claims",
        [
            r"unsupported",
            r"hallucinat",
            r"citation",
            r"source",
            r"makes things up",
            r"makes up",
            r"invente",
        ],
    ),
    (
        "tool-misrouting",
        [
            r"wrong tool",
            r"wrong API",
            r"misrout",
            r"routes to (the )?wrong",
            r"ignores the",
            r"mauvais outil",
        ],
    ),
    (
        "runaway-loop",
        [
            r"never finishes",
            r"infinite",
            r"burns tokens",
            r"boucle",
        ],
    ),
    (
        "context-loss",
        [
            r"forgets",
            r"loses track",
            r"contradicts itself",
            r"oublie",
        ],
    ),
    (
        "monolith-overload",
        [
            r"works for .+ breaks for",
            r"brittle",
            r"mega-prompt",
        ],
    ),
    (
        "no-escalation",
        [
            r"confidently wrong",
            r"should have asked",
            r"silently",
        ],
    ),
    (
        "quality-drift",
        [
            r"sometimes great sometimes",
            r"inconsistent",
            r"instable",
        ],
    ),
]

# Instruction-level triggers for prompt architecture (not failure modes).
INSTRUCTION_PATTERNS: list[str] = [
    r"format",
    r"tone",
    r"ignores?\s+(?:\w+\s+){0,3}instructions?",
    r"style",
]

# Mini-model data / narrow-task signals.
MINI_MODEL_PATTERNS: list[str] = [
    r"same task every time",
    r"thousands of examples",
    r"fine[- ]?tune",
    r"narrow",
    r"repetitive",
]


def _hit_count(text: str, patterns: list[str]) -> int:
    return sum(1 for p in patterns if re.search(p, text, flags=re.IGNORECASE))


def instruction_signal_hits(text: str) -> int:
    return _hit_count(text or "", INSTRUCTION_PATTERNS)


def mini_model_signal_hits(text: str) -> int:
    return _hit_count(text or "", MINI_MODEL_PATTERNS)


def cache_problem(text: str, repo: str | None = None) -> None:
    """Persist problem statement for recommend/contract without re-typing."""
    root = Path(repo or ".")
    cache_dir = root / ".archon"
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / "problem.txt").write_text(text, encoding="utf-8")


def load_cached_problem(repo: str | None = None) -> str | None:
    path = Path(repo or ".") / ".archon" / "problem.txt"
    if path.is_file():
        text = path.read_text(encoding="utf-8").strip()
        return text or None
    return None


def diagnose(text: str, repo: str | None = None) -> dict[str, Any]:
    """Return ranked failure modes from keyword rules."""
    if text:
        cache_problem(text, repo=repo)

    matches: list[dict[str, Any]] = []
    for mode_id, patterns in _RULES:
        hits = _hit_count(text or "", patterns)
        if hits >= 1:
            confidence = 0.9 if hits >= 2 else 0.7
            matches.append({"id": mode_id, "confidence": confidence, "_hits": hits})

    if not matches:
        return {
            "failure_modes": [{"id": "unsupported-claims", "confidence": 0.4}],
            "note": "low-confidence default",
        }

    matches.sort(key=lambda m: (-m["confidence"], -m["_hits"], m["id"]))
    return {
        "failure_modes": [
            {"id": m["id"], "confidence": m["confidence"]} for m in matches
        ]
    }
