"""Basic suite for the BROKEN offline router agent.

These tests intentionally stay green on the broken agent: they check structure
and determinism, not correct routing (Archon contract tests cover that).
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from router_agent import answer, classify  # noqa: E402
from tools import TOOL_BY_NAME  # noqa: E402

SAMPLE = "What is the weather in Paris?"


def test_answer_returns_expected_keys():
    result = answer(SAMPLE)
    assert isinstance(result, dict)
    for key in ("answer", "intent", "handler", "tool", "route"):
        assert key in result
    assert isinstance(result["answer"], str)
    assert result["answer"].strip()
    assert result["tool"] in TOOL_BY_NAME


def test_classify_returns_known_label():
    assert classify(SAMPLE) in {"weather", "news", "math", "unknown"}
    assert classify("Calculate 2 + 2") == "math"
    assert classify("Any news headlines today?") == "news"


def test_answer_is_deterministic():
    assert answer(SAMPLE) == answer(SAMPLE)


def test_tools_are_local_callables():
    assert callable(TOOL_BY_NAME["weather"])
    assert callable(TOOL_BY_NAME["calculator"])
    assert callable(TOOL_BY_NAME["news"])
