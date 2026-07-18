#!/usr/bin/env bash
set -euo pipefail

ARCHON_ROOT="${ARCHON_ROOT:-/Users/oscar/Downloads/archon}"
ARCHON_BIN="${ARCHON_ROOT}/.venv/bin/archon"

export PATH="${ARCHON_ROOT}/.venv/bin:${PATH}"

resolved="$(command -v archon || true)"
if [[ "${resolved}" != "${ARCHON_BIN}" ]]; then
  printf 'archon-tool: expected %s, got %s\n' "${ARCHON_BIN}" "${resolved:-<missing>}" >&2
  printf 'archon-tool: run python3.12 -m venv .venv && .venv/bin/pip install -e . from %s\n' "${ARCHON_ROOT}" >&2
  exit 127
fi

exec archon "$@"
