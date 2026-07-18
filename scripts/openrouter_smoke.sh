#!/usr/bin/env bash
# Smoke-test OpenRouter credentials from .env (never prints the full key).
#
# Usage:
#   ./scripts/openrouter_smoke.sh
#   ./scripts/openrouter_smoke.sh "say hello in one word"
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -f "${ROOT}/.env" ]]; then
  echo "ERROR: missing ${ROOT}/.env — copy .env.example and set OPENROUTER_API_KEY" >&2
  exit 2
fi

# Load .env into this shell (KEY=VALUE lines only).
set -a
# shellcheck disable=SC1091
source "${ROOT}/.env"
set +a

if [[ -z "${OPENROUTER_API_KEY:-}" ]]; then
  echo "ERROR: OPENROUTER_API_KEY is empty in .env" >&2
  exit 2
fi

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

PROMPT="${*:-ping}"
echo "OpenRouter smoke → model=${OPENROUTER_MODEL:-openai/gpt-4o}"
exec "${PYTHON}" -m archon.llm_openrouter "${PROMPT}"
