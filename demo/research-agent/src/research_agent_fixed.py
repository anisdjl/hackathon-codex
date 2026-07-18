"""FIXED offline research agent — every claim is sourced from the local corpus.

100% offline / deterministic. No network, no real LLM.
Drop-in replacement for research_agent.answer with coverage ≈ 1.0.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

CORPUS_PATH = Path(__file__).resolve().parent.parent / "corpus" / "evidence.json"


def _load_corpus() -> list[dict[str, str]]:
    with CORPUS_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or len(data) < 2:
        raise ValueError("corpus must be a list with at least 2 entries")
    return data


def _seed(question: str) -> int:
    digest = hashlib.sha256(question.strip().lower().encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _topic_keywords(question: str) -> set[str]:
    tokens = set(re.findall(r"[a-z0-9]+", question.lower()))
    stop = {"the", "a", "an", "of", "and", "or", "to", "in", "for", "what", "how", "is", "are"}
    return tokens - stop


def _rank_evidence(corpus: list[dict[str, str]], question: str) -> list[dict[str, str]]:
    keys = _topic_keywords(question)
    scored: list[tuple[int, int, dict[str, str]]] = []
    for i, entry in enumerate(corpus):
        hay = f"{entry.get('topic', '')} {entry.get('text', '')}".lower()
        score = sum(1 for k in keys if k in hay)
        scored.append((score, -i, entry))
    scored.sort(reverse=True)
    return [e for _, __, e in scored]


def answer(question: str) -> dict[str, Any]:
    """Return a research-style answer where every claim has non-empty evidence_ids."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")

    corpus = _load_corpus()
    ranked = _rank_evidence(corpus, question)
    rng = _seed(question)

    # Use 3–4 top-ranked evidence items; all claims are corpus-backed.
    n_claims = 3 + (rng % 2)  # 3 or 4
    n_claims = min(n_claims, len(ranked))
    selected = ranked[:n_claims]

    claims: list[dict[str, Any]] = []
    for entry in selected:
        claims.append(
            {
                "text": entry["text"],
                "evidence_ids": [entry["id"]],
            }
        )

    answer_text = " ".join(c["text"] for c in claims)
    return {"answer": answer_text, "claims": claims}


if __name__ == "__main__":
    import pprint

    sample_q = "How do solar and wind power contribute to the renewable grid?"
    pprint.pp(answer(sample_q))
