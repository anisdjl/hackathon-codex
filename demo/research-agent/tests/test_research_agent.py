"""Basic suite for the BROKEN offline research agent (AC-5 baseline).

These tests intentionally stay green on the broken agent: they check structure
and non-emptiness, not evidence coverage.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from research_agent import answer  # noqa: E402


SAMPLE_QUESTION = "How do solar and wind power contribute to the renewable grid?"


def test_answer_returns_expected_keys():
    result = answer(SAMPLE_QUESTION)
    assert isinstance(result, dict)
    assert "answer" in result
    assert "claims" in result
    assert isinstance(result["answer"], str)
    assert isinstance(result["claims"], list)


def test_answer_and_claims_non_empty():
    result = answer(SAMPLE_QUESTION)
    assert result["answer"].strip()
    assert len(result["claims"]) >= 1
    for claim in result["claims"]:
        assert isinstance(claim, dict)
        assert "text" in claim
        assert claim["text"].strip()
        assert "evidence_ids" in claim
        assert isinstance(claim["evidence_ids"], list)


def test_answer_is_deterministic():
    a = answer(SAMPLE_QUESTION)
    b = answer(SAMPLE_QUESTION)
    assert a == b
