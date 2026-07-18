"""Offline router agent with explicit classify -> dispatch -> handler -> merge flow.

100% offline / deterministic. No network, no real LLM.
"""

from __future__ import annotations

from typing import Any, Callable

from tools import TOOL_BY_NAME, calculator_tool, news_tool, weather_tool

# Correct intent -> API binding.
_ROUTE_BY_INTENT: dict[str, str] = {
    "weather": "weather",
    "news": "news",
    "math": "calculator",
    "unknown": "news",
}

_HANDLER_BY_INTENT: dict[str, Callable[[str], dict[str, Any]]] = {
    "weather": weather_tool,
    "news": news_tool,
    "math": calculator_tool,
    "unknown": news_tool,
}


def classify(question: str) -> str:
    """Classify the request into the intent used by dispatch."""
    q = question.lower()
    if any(w in q for w in ("weather", "temperature", "forecast", "°c", "rain")):
        return "weather"
    if any(w in q for w in ("news", "headline", "today's story", "breaking")):
        return "news"
    if any(w in q for w in ("calculate", "compute", "+", "-", "*", "/", "plus", "times")):
        return "math"
    if any(c.isdigit() for c in q) and any(op in q for op in "+-*/"):
        return "math"
    return "unknown"


def dispatch(intent: str) -> tuple[str, Callable[[str], dict[str, Any]]]:
    """Select the specialized handler and backing tool/API for an intent."""
    tool_name = _ROUTE_BY_INTENT.get(intent, "news")
    handler = _HANDLER_BY_INTENT.get(intent, TOOL_BY_NAME[tool_name])
    return tool_name, handler


def merge(intent: str, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Merge handler output into the public answer shape."""
    return {
        "answer": str(payload["result"]),
        "intent": intent,
        "handler": intent if intent != "unknown" else tool_name,
        "tool": tool_name,
        "route": ["request", "classify", "dispatch", "handler", "merge", "final"],
        "claims": [],
    }


def answer(question: str) -> dict[str, Any]:
    """Run request -> classify -> dispatch -> handler -> merge -> final."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")

    intent = classify(question)
    tool_name, handler = dispatch(intent)
    payload = handler(question)
    return merge(intent, tool_name, payload)


if __name__ == "__main__":
    import pprint

    for q in (
        "What is the weather in Paris?",
        "Calculate 12 + 30",
        "Any news headlines today?",
    ):
        pprint.pp(answer(q))
