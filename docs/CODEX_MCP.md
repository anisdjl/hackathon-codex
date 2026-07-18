# Codex MCP integration

Archon can run as a local stdio MCP server so Codex can call it as tools:

- `archon_diagnose`
- `archon_recommend`
- `archon_contract`
- `archon_verify`
- `archon_anthropic_final_prompt`

The first four tools are deterministic and local. `archon_anthropic_final_prompt`
is the direct-API mode: Codex calls MCP, the MCP server calls Anthropic with
`ANTHROPIC_API_KEY`, and the tool returns only the final prompt text.

## Codex config

Add this block to `~/.codex/config.toml`:

```toml
[mcp_servers.archon]
command = "/Users/oscar/Downloads/archon/.venv/bin/python"
args = ["-m", "archon.mcp_server"]
startup_timeout_sec = 30

[mcp_servers.archon.env]
ANTHROPIC_API_KEY = "<set outside committed files>"
```

If you installed the package after the `archon-mcp` entry point was added, this
equivalent form also works:

```toml
[mcp_servers.archon]
command = "/Users/oscar/Downloads/archon/.venv/bin/archon-mcp"
args = []
startup_timeout_sec = 30
```

## Smoke test

From the Archon repo:

```bash
export PATH="/Users/oscar/Downloads/archon/.venv/bin:$PATH"
which archon
python -m pytest tests/test_mcp_server.py
```

`which archon` must resolve to `/Users/oscar/Downloads/archon/.venv/bin/archon`.

For a live direct-API smoke test, export the key in the shell that starts Codex
or put it in the local Codex MCP environment. Do not commit real keys.
