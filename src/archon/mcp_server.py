"""Minimal stdio MCP server exposing Archon commands as Codex tools.

This intentionally uses only the Python standard library. Archon itself is a
deterministic local CLI, so the MCP layer should not require another runtime
SDK or any external LLM/API key.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, TextIO

from archon import __version__
from archon.contract import build_contract, render_markdown, write_outputs
from archon.diagnose import diagnose
from archon.recommend import recommend
from archon.verify import run_verify

PROTOCOL_VERSION = "2024-11-05"


TOOLS: list[dict[str, Any]] = [
    {
        "name": "archon_diagnose",
        "description": "Diagnose an AI-agent architecture problem into failure modes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Free-text problem statement.",
                },
                "repo": {
                    "type": "string",
                    "description": "Target repository path. Defaults to current directory.",
                    "default": ".",
                },
            },
            "required": ["text"],
        },
    },
    {
        "name": "archon_recommend",
        "description": "Select the architecture pattern Archon recommends for a problem.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Problem statement. Optional if diagnose cached one in repo.",
                },
                "repo": {
                    "type": "string",
                    "description": "Target repository path. Defaults to current directory.",
                    "default": ".",
                },
            },
        },
    },
    {
        "name": "archon_contract",
        "description": "Generate archon_contract.json and codex_prompt.md for Codex to implement.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Problem statement. Optional if diagnose cached one in repo.",
                },
                "repo": {
                    "type": "string",
                    "description": "Target repository path. Defaults to current directory.",
                    "default": ".",
                },
                "output": {
                    "type": "string",
                    "description": "Contract JSON output path, relative to repo unless absolute.",
                    "default": "archon_contract.json",
                },
                "prompt_output": {
                    "type": "string",
                    "description": "Rendered Codex prompt path, relative to repo unless absolute.",
                    "default": "codex_prompt.md",
                },
            },
        },
    },
    {
        "name": "archon_verify",
        "description": "Verify a repository implementation against an Archon contract.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contract": {
                    "type": "string",
                    "description": "Path to archon_contract.json, relative to repo unless absolute.",
                    "default": "archon_contract.json",
                },
                "repo": {
                    "type": "string",
                    "description": "Target repository path. Defaults to current directory.",
                    "default": ".",
                },
            },
        },
    },
    {
        "name": "archon_anthropic_final_prompt",
        "description": (
            "Call Anthropic directly and return only the final Codex implementation "
            "prompt text. Requires ANTHROPIC_API_KEY in the MCP server environment."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Agent architecture problem statement.",
                },
                "repo": {
                    "type": "string",
                    "description": "Target repository path used to build Archon context.",
                    "default": ".",
                },
                "model": {
                    "type": "string",
                    "description": "Anthropic model id.",
                    "default": "claude-sonnet-4-6",
                },
                "max_tokens": {
                    "type": "integer",
                    "description": "Maximum output tokens for the final prompt.",
                    "default": 2048,
                },
            },
            "required": ["text"],
        },
    },
]


def _json_text(payload: Any) -> dict[str, Any]:
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(payload, indent=2, ensure_ascii=False),
            }
        ]
    }


def _plain_text(text: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}]}


def _repo_path(args: dict[str, Any]) -> Path:
    return Path(str(args.get("repo") or ".")).resolve()


def _output_path(repo: Path, value: Any, default: str) -> str:
    path = Path(str(value or default))
    if not path.is_absolute():
        path = repo / path
    return str(path)


def _anthropic_final_prompt(
    *,
    problem: str,
    repo: Path,
    model: str,
    max_tokens: int,
) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY is required in the MCP server environment")

    contract = build_contract(text=problem, repo=str(repo))
    archon_context = render_markdown(contract)
    body = {
        "model": model,
        "max_tokens": max_tokens,
        "system": (
            "You are Archon, a prompt engineer for Codex. Return only the final "
            "Codex implementation prompt. Do not include analysis, markdown fences, "
            "tool-call JSON, status text, or explanations outside the prompt."
        ),
        "messages": [
            {
                "role": "user",
                "content": (
                    "Create the final prompt Codex should receive for this agent "
                    "architecture task. Preserve the binding Archon contract, "
                    "allowed files, workflow, acceptance criteria, stop conditions, "
                    "and verification command.\n\n"
                    f"User problem:\n{problem}\n\n"
                    f"Archon contract rendering:\n{archon_context}"
                ),
            }
        ],
    }
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Anthropic HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Anthropic network error: {exc.reason}") from exc

    blocks = payload.get("content")
    if not isinstance(blocks, list):
        raise RuntimeError("Unexpected Anthropic response: missing content blocks")
    text_parts = [
        str(block.get("text") or "")
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    final_prompt = "\n".join(part for part in text_parts if part).strip()
    if not final_prompt:
        raise RuntimeError("Anthropic response did not contain final prompt text")
    return final_prompt


def _call_tool(name: str, arguments: Any) -> dict[str, Any]:
    args = arguments if isinstance(arguments, dict) else {}
    repo = _repo_path(args)

    if name == "archon_diagnose":
        text = str(args.get("text") or "").strip()
        if not text:
            raise ValueError("archon_diagnose requires non-empty text")
        return _json_text(diagnose(text, repo=str(repo)))

    if name == "archon_recommend":
        text_arg = args.get("text")
        text = str(text_arg).strip() if text_arg is not None else None
        return _json_text(recommend(text=text, repo=str(repo)))

    if name == "archon_contract":
        text_arg = args.get("text")
        text = str(text_arg).strip() if text_arg is not None else None
        contract = build_contract(text=text, repo=str(repo))
        contract_path, prompt_path = write_outputs(
            contract,
            output_json=_output_path(repo, args.get("output"), "archon_contract.json"),
            output_md=_output_path(repo, args.get("prompt_output"), "codex_prompt.md"),
        )
        public = {k: v for k, v in contract.items() if not k.startswith("_")}
        return _json_text(
            {
                "contract": public,
                "archon_contract_path": contract_path,
                "codex_prompt_path": prompt_path,
            }
        )

    if name == "archon_verify":
        contract_path = _output_path(repo, args.get("contract"), "archon_contract.json")
        return _json_text(run_verify(contract_path, repo=repo))

    if name == "archon_anthropic_final_prompt":
        text = str(args.get("text") or "").strip()
        if not text:
            raise ValueError("archon_anthropic_final_prompt requires non-empty text")
        model = str(args.get("model") or os.environ.get("ANTHROPIC_MODEL") or "claude-sonnet-4-6")
        max_tokens = int(args.get("max_tokens") or 2048)
        return _plain_text(
            _anthropic_final_prompt(
                problem=text,
                repo=repo,
                model=model,
                max_tokens=max_tokens,
            )
        )

    raise ValueError(f"unknown tool: {name}")


def handle_request(message: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC request/notification."""
    request_id = message.get("id")
    method = message.get("method")

    if request_id is None:
        return None

    try:
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "archon", "version": __version__},
                },
            }

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"tools": TOOLS},
            }

        if method == "tools/call":
            params = message.get("params") if isinstance(message.get("params"), dict) else {}
            result = _call_tool(
                str(params.get("name") or ""),
                params.get("arguments") if isinstance(params, dict) else {},
            )
            return {"jsonrpc": "2.0", "id": request_id, "result": result}

        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"method not found: {method}"},
        }
    except Exception as exc:  # noqa: BLE001 - MCP tool errors must be serialized.
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32000, "message": str(exc)},
        }


def serve(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    """Serve newline-delimited JSON-RPC messages over stdio."""
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ValueError("JSON-RPC message must be an object")
            response = handle_request(message)
        except Exception as exc:  # noqa: BLE001 - keep server alive after bad input.
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": str(exc)},
            }
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> None:
    serve()


if __name__ == "__main__":
    main()
