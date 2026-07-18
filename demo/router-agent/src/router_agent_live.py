"""OPTIONAL live graph agent — OpenRouter classifies; local tools still handle.

Offline demos remain default (`router_agent.py` / `router_agent_fixed.py`).
Enable with ARCHON_LIVE=1 or by running this module / scripts/run_graph_live.sh.

Flow: request → LLM classify → dispatch → local handler → merge → final
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable

# Allow `python src/router_agent_live.py` from demo/router-agent
_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from tools import TOOL_BY_NAME, calculator_tool, news_tool, weather_tool

# Repo root on path for `archon.llm_openrouter` when not installed editable.
_ROOT = Path(__file__).resolve().parents[3]
_SRC_ARCHON = _ROOT / "src"
if _SRC_ARCHON.is_dir() and str(_SRC_ARCHON) not in sys.path:
    sys.path.insert(0, str(_SRC_ARCHON))

from archon.llm_openrouter import complete, load_dotenv  # noqa: E402

_CORRECT_ROUTE: dict[str, str] = {
    "weather": "weather",
    "news": "news",
    "math": "calculator",
    "unknown": "news",
}

_HANDLERS: dict[str, Callable[[str], dict[str, Any]]] = {
    "weather": weather_tool,
    "news": news_tool,
    "math": calculator_tool,
    "unknown": news_tool,
}

_VALID_INTENTS = frozenset(_CORRECT_ROUTE)

_CLASSIFY_SYSTEM = """You are a request classifier for a tool-routing agent.
Reply with ONLY one lowercase label, no punctuation or explanation:
weather | news | math | unknown

Rules:
- weather: temperature, forecast, rain, city weather
- news: headlines, breaking news, today's stories
- math: calculate, compute, arithmetic expressions
- unknown: anything else
"""


def live_enabled() -> bool:
    return os.environ.get("ARCHON_LIVE", "").strip() in ("1", "true", "yes", "on")


def classify_live(question: str) -> str:
    """Ask OpenRouter for an intent label; fall back to unknown on parse fail."""
    load_dotenv(_ROOT / ".env")
    raw = complete(
        f"Classify this user request:\n{question}",
        system=_CLASSIFY_SYSTEM,
    )
    token = raw.strip().lower().split()[0] if raw.strip() else "unknown"
    token = re.sub(r"[^a-z]", "", token)
    if token in _VALID_INTENTS:
        return token
    # Sometimes models return JSON {"intent":"weather"}
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            cand = str(obj.get("intent") or obj.get("label") or "").strip().lower()
            if cand in _VALID_INTENTS:
                return cand
    except json.JSONDecodeError:
        pass
    for label in _VALID_INTENTS:
        if label in raw.lower():
            return label
    return "unknown"


def classify_offline(question: str) -> str:
    """Same keyword classifier as the fixed offline agent (no network)."""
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


def classify(question: str) -> str:
    if live_enabled():
        return classify_live(question)
    return classify_offline(question)


def dispatch(intent: str) -> tuple[str, Callable[[str], dict[str, Any]]]:
    tool_name = _CORRECT_ROUTE.get(intent, "news")
    handler = _HANDLERS.get(intent, TOOL_BY_NAME[tool_name])
    return tool_name, handler


def merge(intent: str, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "answer": str(payload["result"]),
        "intent": intent,
        "handler": intent if intent != "unknown" else tool_name,
        "tool": tool_name,
        "route": ["request", "classify", "dispatch", "handler", "merge", "final"],
        "live": live_enabled(),
        "claims": [],
    }


def answer(question: str) -> dict[str, Any]:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")
    intent = classify(question)
    tool_name, handler = dispatch(intent)
    payload = handler(question)
    return merge(intent, tool_name, payload)


if __name__ == "__main__":
    import pprint

    # Force live when invoked as this script (smoke / demo).
    os.environ.setdefault("ARCHON_LIVE", "1")
    load_dotenv(_ROOT / ".env")
    queries = sys.argv[1:] or [
        "What is the weather in Paris?",
        "Calculate 12 + 30",
        "Any news headlines today?",
    ]
    for q in queries:
        print(f"\n>>> {q}")
        pprint.pp(answer(q))
