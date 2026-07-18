"""Thin OpenRouter chat client (stdlib urllib). Optional live LLM path.

Offline demos (`demo/research-agent`, `demo/router-agent`) stay network-free
by default. Use this module only when OPENROUTER_API_KEY is set / ARCHON_LIVE=1.

Never log or print the full API key.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_BASE = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-4o"


def _mask_key(key: str) -> str:
    if len(key) <= 12:
        return "***"
    return f"{key[:10]}…{key[-4:]}"


def load_dotenv(path: str | Path | None = None) -> dict[str, str]:
    """Load KEY=VALUE pairs from a .env file into os.environ (no overwrite)."""
    if path is None:
        # Prefer CWD, then walk up from this package to the repo root.
        candidates = [
            Path.cwd() / ".env",
            Path(__file__).resolve().parents[2] / ".env",
        ]
    else:
        candidates = [Path(path)]

    loaded: dict[str, str] = {}
    for env_path in candidates:
        if not env_path.is_file():
            continue
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("'").strip('"')
            if not key:
                continue
            loaded[key] = value
            os.environ.setdefault(key, value)
        break
    return loaded


def get_config() -> dict[str, str]:
    load_dotenv()
    key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return {
        "api_key": key,
        "model": (os.environ.get("OPENROUTER_MODEL") or DEFAULT_MODEL).strip(),
        "referer": (
            os.environ.get("OPENROUTER_REFERER")
            or "https://github.com/archon-hackathon"
        ).strip(),
        "title": (os.environ.get("OPENROUTER_TITLE") or "Archon").strip(),
        "base_url": (
            os.environ.get("OPENROUTER_BASE_URL") or DEFAULT_BASE
        ).strip(),
    }


def chat(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float = 0.0,
    timeout: float = 60.0,
) -> str:
    """Send a chat completion; return the assistant message content."""
    cfg = get_config()
    body: dict[str, Any] = {
        "model": model or cfg["model"],
        "messages": messages,
        "temperature": temperature,
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        cfg["base_url"],
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
            "HTTP-Referer": cfg["referer"],
            "X-Title": cfg["title"],
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(
            f"OpenRouter HTTP {exc.code} (key={_mask_key(cfg['api_key'])}): {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"OpenRouter network error: {exc.reason}") from exc

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected OpenRouter response shape: {payload!r}") from exc
    if not isinstance(content, str):
        raise RuntimeError(f"OpenRouter content is not a string: {content!r}")
    return content.strip()


def complete(prompt: str, *, system: str | None = None) -> str:
    """Convenience: one user prompt (+ optional system) → reply text."""
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return chat(messages)


def main(argv: list[str] | None = None) -> int:
    """Smoke CLI: python -m archon.llm_openrouter \"ping\""""
    args = list(sys.argv[1:] if argv is None else argv)
    prompt = " ".join(args).strip() or "ping"
    try:
        cfg = get_config()
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"model: {cfg['model']}", file=sys.stderr)
    print(f"key:   {_mask_key(cfg['api_key'])}", file=sys.stderr)
    try:
        reply = complete(prompt)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(reply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
