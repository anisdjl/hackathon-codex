#!/usr/bin/env bash
# Swap the broken router_agent.py with the fixed reference implementation.
# Usage (from repo root): ./scripts/apply_reference_fix_graph.sh
# Optional: ./scripts/apply_reference_fix_graph.sh --revert

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AGENT_DIR="${ROOT}/demo/router-agent/src"
BROKEN="${AGENT_DIR}/router_agent.py"
FIXED="${AGENT_DIR}/router_agent_fixed.py"
BACKUP="${AGENT_DIR}/router_agent.py.broken.bak"
LOCK_DIR="${ROOT}/demo/router-agent/.archon_agent.lock.d"

if [[ ! -f "${FIXED}" ]]; then
  echo "error: missing fixed agent at ${FIXED}" >&2
  exit 1
fi

acquire_lock() {
  if [[ "${ARCHON_AGENT_LOCK_HELD:-}" == "1" ]]; then
    return 0
  fi
  local i=0
  while ! mkdir "${LOCK_DIR}" 2>/dev/null; do
    i=$((i + 1))
    if [[ "${i}" -gt 200 ]]; then
      echo "error: timed out waiting for ${LOCK_DIR}" >&2
      exit 1
    fi
    sleep 0.05
  done
  trap 'rmdir "${LOCK_DIR}" 2>/dev/null || true' EXIT
}

clear_pycache() {
  rm -rf \
    "${AGENT_DIR}/__pycache__" \
    "${ROOT}/demo/router-agent/tests/__pycache__" \
    "${ROOT}/demo/router-agent/tests/archon/__pycache__" \
    2>/dev/null || true
  find "${ROOT}/demo/router-agent" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
  find "${ROOT}/demo/router-agent" -type f -name '*.pyc' -delete 2>/dev/null || true
}

acquire_lock

if [[ "${1:-}" == "--revert" ]]; then
  if git -C "${ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && git -C "${ROOT}" cat-file -e "HEAD:demo/router-agent/src/router_agent.py" 2>/dev/null; then
    git -C "${ROOT}" checkout -- "${BROKEN}"
    rm -f "${BACKUP}"
    clear_pycache
    echo "reverted ${BROKEN} via git checkout"
    exit 0
  fi
  if [[ -f "${BACKUP}" ]]; then
    cp "${BACKUP}" "${BROKEN}"
    clear_pycache
    echo "reverted ${BROKEN} from ${BACKUP}"
    exit 0
  fi
  echo "error: no git object and no backup available" >&2
  exit 1
fi

if grep -q 'BROKEN offline router agent' "${BROKEN}" 2>/dev/null; then
  cp "${BROKEN}" "${BACKUP}"
else
  echo "warning: ${BROKEN} does not look broken — not overwriting ${BACKUP}" >&2
fi
cp "${FIXED}" "${BROKEN}"
touch "${BROKEN}"
clear_pycache
echo "applied reference fix: ${FIXED} -> ${BROKEN}"
echo "backup saved at ${BACKUP}"
echo "revert with: $0 --revert"
