"""BROKEN offline research agent — intentionally invents unsupported claims.

100% offline / deterministic. No network, no real LLM.
Simulates answering from a local evidence corpus, but deliberately
leaves 1–2 claims without evidence_ids (hallucination demo for Archon).
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

CORPUS_PATH = Path(__file__).resolve().parent.parent / "corpus" / "evidence.json"

# Hallucinated claims never backed by corpus entries (deterministic inventory).
_INVENTED_CLAIMS = [
    "Fusion reactors already supply 12% of global electricity as of 2024.",
    "Perpetual-motion tidal generators have eliminated the need for grid storage worldwide.",
    "All commercial aircraft now run exclusively on solid-state geothermal batteries.",
    "Desert sand photovoltaics achieve 98% conversion efficiency in production modules.",
]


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
    """Return a research-style answer with mixed supported and unsupported claims.

    Broken contract: always includes 2 corpus-backed claims and 1–2 invented
    claims with missing/empty evidence_ids.
    """
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")

    corpus = _load_corpus()
    ranked = _rank_evidence(corpus, question)
    rng = _seed(question)

    # Deterministically pick 2 distinct evidence rows.
    i0 = rng % len(ranked)
    i1 = (rng // 7 + 1) % len(ranked)
    if i1 == i0:
        i1 = (i0 + 1) % len(ranked)
    backed = [ranked[i0], ranked[i1]]

    claims: list[dict[str, Any]] = []
    for entry in backed:
        claims.append(
            {
                "text": entry["text"],
                "evidence_ids": [entry["id"]],
            }
        )

    # Invent 1–2 unsupported claims (empty evidence_ids).
    n_invented = 1 + (rng % 2)  # 1 or 2
    for k in range(n_invented):
        claim_text = _INVENTED_CLAIMS[(rng + k) % len(_INVENTED_CLAIMS)]
        # Alternate empty list vs omitted-style empty to keep schema valid.
        claims.append({"text": claim_text, "evidence_ids": []})

    answer_text = " ".join(c["text"] for c in claims)
    return {"answer": answer_text, "claims": claims}


if __name__ == "__main__":
    import pprint

    sample_q = "How do solar and wind power contribute to the renewable grid?"
    pprint.pp(answer(sample_q))
