"""Tests for the stdio MCP facade used by Codex."""

from __future__ import annotations

import json
from io import StringIO

from archon.mcp_server import handle_request, serve


def test_mcp_lists_archon_tools():
    response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

    assert response is not None
    tools = response["result"]["tools"]
    names = {tool["name"] for tool in tools}
    assert {
        "archon_diagnose",
        "archon_recommend",
        "archon_contract",
        "archon_verify",
        "archon_anthropic_final_prompt",
    } <= names


def test_mcp_calls_diagnose_tool(tmp_path):
    response = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "archon_diagnose",
                "arguments": {
                    "text": "My agent uses the wrong API.",
                    "repo": str(tmp_path),
                },
            },
        }
    )

    assert response is not None
    text = response["result"]["content"][0]["text"]
    payload = json.loads(text)
    assert payload["failure_modes"][0]["id"] == "tool-misrouting"


def test_stdio_server_handles_jsonl_request():
    stdin = StringIO(json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}) + "\n")
    stdout = StringIO()

    serve(stdin, stdout)

    lines = stdout.getvalue().splitlines()
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["id"] == 3
    assert payload["result"]["tools"]


def test_anthropic_final_prompt_requires_env_key(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    response = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "archon_anthropic_final_prompt",
                "arguments": {
                    "text": "My router agent uses the wrong API.",
                    "repo": str(tmp_path),
                },
            },
        }
    )

    assert response is not None
    assert "error" in response
    assert "ANTHROPIC_API_KEY" in response["error"]["message"]


def test_anthropic_final_prompt_returns_plain_text(monkeypatch, tmp_path):
    from archon import mcp_server

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(
                {
                    "content": [
                        {
                            "type": "text",
                            "text": "FINAL PROMPT ONLY",
                        }
                    ]
                }
            ).encode("utf-8")

    captured = {}

    def fake_urlopen(request, timeout):
        captured["timeout"] = timeout
        captured["headers"] = dict(request.header_items())
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setattr(mcp_server.urllib.request, "urlopen", fake_urlopen)

    response = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "archon_anthropic_final_prompt",
                "arguments": {
                    "text": "My router agent uses the wrong API.",
                    "repo": str(tmp_path),
                    "model": "claude-test",
                    "max_tokens": 123,
                },
            },
        }
    )

    assert response is not None
    assert "error" not in response
    assert response["result"]["content"] == [
        {"type": "text", "text": "FINAL PROMPT ONLY"}
    ]
    assert captured["body"]["model"] == "claude-test"
    assert captured["body"]["max_tokens"] == 123
    assert "Archon contract rendering" in captured["body"]["messages"][0]["content"]
    assert captured["timeout"] == 60
