"""Archon acceptance tests for the router-agent workflow graph.

FAIL on the deliberately broken misrouting agent; PASS after reference fix.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from router_agent import answer, classify

# Fixture requests → expected intent / correct tool (API).
ROUTE_FIXTURES = [
    ("What is the weather in Paris today?", "weather", "weather"),
    ("Calculate 12 + 30 for me", "math", "calculator"),
    ("Any news headlines today?", "news", "news"),
]


def test_classifier_routes():
    """AC-1: classifier (and answer.intent) routes each fixture to expected handler."""
    for question, expected_intent, _expected_tool in ROUTE_FIXTURES:
        assert classify(question) == expected_intent, question
        result = answer(question)
        assert result["intent"] == expected_intent, question
        # After fix, handler label matches intent (or math→calculator via tool).
        if expected_intent == "math":
            assert result["handler"] in {"math", "calculator"}, result
        else:
            assert result["handler"] == expected_intent, result


def test_correct_api_selected():
    """AC-2: wrong-API path is no longer selected for known fixtures."""
    for question, expected_intent, expected_tool in ROUTE_FIXTURES:
        result = answer(question)
        assert result["tool"] == expected_tool, (
            f"{question!r}: expected tool={expected_tool!r}, got {result['tool']!r} "
            f"(intent={result.get('intent')!r})"
        )
        # Explicit anti-misrouting asserts (broken baseline fails these).
        if expected_intent == "weather":
            assert result["tool"] != "calculator"
        if expected_intent == "news":
            assert result["tool"] != "weather"
        if expected_intent == "math":
            assert result["tool"] != "news"
