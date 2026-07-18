#!/usr/bin/env bash
# Run the OPTIONAL live graph agent (OpenRouter classify + local tools).
# Offline demos / archon verify stay unchanged — this path is opt-in only.
#
# Usage:
#   ./scripts/run_graph_live.sh
#   ./scripts/run_graph_live.sh "What is the weather in Tokyo?"
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -f "${ROOT}/.env" ]]; then
  echo "ERROR: missing ${ROOT}/.env — copy .env.example and set OPENROUTER_API_KEY" >&2
  exit 2
fi

set -a
# shellcheck disable=SC1091
source "${ROOT}/.env"
set +a

export ARCHON_LIVE=1

PYTHON="${ROOT}/.venv/bin/python"
if [[ ! -x "${PYTHON}" ]]; then
  if command -v python3.12 >/dev/null 2>&1; then
    python3.12 -m venv "${ROOT}/.venv"
  else
    echo "ERROR: python3.12 required" >&2
    exit 1
  fi
  "${ROOT}/.venv/bin/pip" install -e "${ROOT}" >/dev/null
  PYTHON="${ROOT}/.venv/bin/python"
fi

echo "Live graph agent (ARCHON_LIVE=1, model=${OPENROUTER_MODEL:-openai/gpt-4o})"
echo "Offline demos remain default for archon verify."
echo ""

if [[ "$#" -gt 0 ]]; then
  exec "${PYTHON}" "${ROOT}/demo/router-agent/src/router_agent_live.py" "$@"
fi

exec "${PYTHON}" "${ROOT}/demo/router-agent/src/router_agent_live.py" \
  "What is the weather in Paris?" \
  "Calculate 12 + 30" \
  "Any news headlines today?"
