"""Deterministic failure-mode → one-of-five architecture selection."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from archon.diagnose import (
    diagnose,
    instruction_signal_hits,
    load_cached_problem,
    mini_model_signal_hits,
)

_ARCH_DIR = Path(__file__).resolve().parent / "architectures"

# Least → most invasive (tie-break: prefer earlier / less invasive).
_TIE_BREAK_ORDER = ("prompt", "loop", "graph", "goal", "mini-model")

_ARCH_FILES = (
    "prompt.yaml",
    "loop.yaml",
    "goal.yaml",
    "graph.yaml",
    "mini_model.yaml",
)

_STRUCTURAL_MODES = frozenset(
    {
        "unsupported-claims",
        "tool-misrouting",
        "runaway-loop",
        "context-loss",
        "monolith-overload",
        "no-escalation",
        "quality-drift",
    }
)


def load_architectures() -> list[dict[str, Any]]:
    arches: list[dict[str, Any]] = []
    for name in _ARCH_FILES:
        path = _ARCH_DIR / name
        with path.open(encoding="utf-8") as fh:
            arches.append(yaml.safe_load(fh))
    return arches


def _resolve_text(text: str | None, repo: str | None) -> str:
    if text and text.strip():
        return text.strip()
    cached = load_cached_problem(repo)
    if cached:
        return cached
    return (
        "The research agent gives plausible answers but often includes "
        "unsupported claims and misses citations."
    )


def _mode_confidence(failure_modes: list[dict[str, Any]]) -> dict[str, float]:
    return {m["id"]: float(m["confidence"]) for m in failure_modes}


def _has_structural(diagnosis: dict[str, Any]) -> bool:
    """True when diagnose found real structural modes (not low-confidence default)."""
    if diagnosis.get("note") == "low-confidence default":
        return False
    return any(m["id"] in _STRUCTURAL_MODES for m in diagnosis["failure_modes"])


def recommend_full(text: str | None = None, repo: str | None = None) -> dict[str, Any]:
    """Return architecture block plus internal `_architecture` / `_diagnosis`."""
    statement = _resolve_text(text, repo)
    diagnosis = diagnose(statement, repo=repo)
    failure_modes = diagnosis["failure_modes"]
    conf = _mode_confidence(failure_modes)
    arches = load_architectures()
    by_id = {a["id"]: a for a in arches}

    instr_hits = instruction_signal_hits(statement)
    mini_hits = mini_model_signal_hits(statement)
    structural = _has_structural(diagnosis)

    scores: dict[str, float] = {a["id"]: 0.0 for a in arches}
    trace: list[str] = []

    # Base score: sum confidence of fixed failure modes.
    for arch in arches:
        aid = arch["id"]
        for mode_id in arch.get("fixes") or []:
            if mode_id in conf:
                scores[aid] += conf[mode_id]
                trace.append(
                    f"R-10: `{mode_id}` confidence {conf[mode_id]} "
                    f"adds to `{aid}` (fixes)."
                )

    # Instruction bonus → prompt; priority when no structural failure mode.
    if instr_hits:
        bonus = 1.0 if not structural else 0.3
        scores["prompt"] += bonus
        trace.append(
            f"R-01: instruction-level signals ({instr_hits} hit(s)) "
            f"bonus +{bonus} → `prompt`"
            + ("" if structural else " (priority: no structural failure mode).")
        )

    # Mini-model needs quality-drift + narrow/data signals.
    if mini_hits and ("quality-drift" in conf or mini_hits >= 2):
        bonus = 0.5 * mini_hits
        if "quality-drift" in conf:
            bonus += 0.4
        scores["mini-model"] += bonus
        trace.append(
            f"R-30: mini-model signals ({mini_hits} hit(s)) bonus +{bonus:.1f} "
            f"→ `mini-model`."
        )
    elif "quality-drift" in conf and mini_hits == 0:
        # Prefer loop for plain quality-drift without data/narrow signals.
        scores["loop"] += 0.2
        trace.append(
            "R-22: `quality-drift` without fine-tune/data signals → "
            "bonus +0.2 to `loop` over `mini-model`."
        )

    if diagnosis.get("note"):
        trace.insert(0, f"R-00: {diagnosis['note']} — using `{failure_modes[0]['id']}`.")

    # Winner: highest score; tie-break least invasive.
    order_index = {p: i for i, p in enumerate(_TIE_BREAK_ORDER)}
    ranked = sorted(
        scores.keys(),
        key=lambda pid: (-scores[pid], order_index[pid]),
    )
    winner_id = ranked[0]
    # If everything scored 0, fall back to prompt when instruction hits else loop.
    if scores[winner_id] == 0.0:
        winner_id = "prompt" if instr_hits else "loop"
        trace.append(
            f"R-99: all scores zero — fallback `{winner_id}`."
        )

    chosen = by_id[winner_id]
    top_score = scores[winner_id]
    tied = [p for p in ranked if scores[p] == top_score]
    if len(tied) > 1:
        trace.append(
            "R-90: tie-break priority (least→most invasive): "
            "prompt < loop < graph < goal < mini-model "
            f"— selected `{winner_id}` among {tied}."
        )
    else:
        trace.append(
            f"R-91: winner `{winner_id}` score={top_score:.2f} "
            "(tie-break order prompt < loop < graph < goal < mini-model)."
        )

    rejected: list[dict[str, str]] = []
    for arch in arches:
        if arch["id"] == winner_id:
            continue
        reason = arch.get("anti_patterns") or f"lower score than `{winner_id}`"
        rejected.append(
            {
                "pattern": arch["id"],
                "reason": f"score={scores[arch['id']]:.2f}; {reason}",
            }
        )

    return {
        "pattern": winner_id,
        "selection_trace": trace,
        "rejected_alternatives": rejected,
        "_architecture": chosen,
        "_diagnosis": diagnosis,
        "_problem_text": statement,
        "_scores": scores,
    }


def recommend(text: str | None = None, repo: str | None = None) -> dict[str, Any]:
    """Return the public architecture block."""
    full = recommend_full(text, repo=repo)
    return {
        "pattern": full["pattern"],
        "selection_trace": full["selection_trace"],
        "rejected_alternatives": full["rejected_alternatives"],
    }
