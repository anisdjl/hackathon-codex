"""Fake local tools for the offline router-agent demo. No network."""

from __future__ import annotations

import re
from typing import Any

# Deterministic fake weather table (city → report).
_WEATHER: dict[str, str] = {
    "paris": "Paris: 18°C, light rain",
    "london": "London: 14°C, overcast",
    "tokyo": "Tokyo: 22°C, clear",
    "default": "Unknown city: 20°C, partly cloudy",
}

_NEWS_HEADLINES: list[str] = [
    "Local council expands bike lanes downtown.",
    "Tech firm ships offline-first research toolkit.",
    "Scientists publish open corpus of renewable facts.",
]


def weather_tool(query: str) -> dict[str, Any]:
    """Fake weather API — keyword city lookup."""
    q = query.lower()
    city = "default"
    for name in _WEATHER:
        if name != "default" and name in q:
            city = name
            break
    return {"tool": "weather", "result": _WEATHER[city]}


def calculator_tool(query: str) -> dict[str, Any]:
    """Fake calculator — evaluate a simple a(+|-|*|/)b expression if present."""
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)", query)
    if not m:
        return {"tool": "calculator", "result": "no expression found"}
    a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
    ops = {
        "+": a + b,
        "-": a - b,
        "*": a * b,
        "/": (a / b) if b != 0 else float("nan"),
    }
    return {"tool": "calculator", "result": str(ops[op])}


def news_tool(query: str) -> dict[str, Any]:
    """Fake news API — return a headline; pick by hash of query for determinism."""
    idx = sum(ord(c) for c in query.lower()) % len(_NEWS_HEADLINES)
    return {"tool": "news", "result": _NEWS_HEADLINES[idx]}


TOOL_BY_NAME = {
    "weather": weather_tool,
    "calculator": calculator_tool,
    "news": news_tool,
}
