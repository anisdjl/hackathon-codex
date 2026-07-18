#!/usr/bin/env bash
# Swap the broken research_agent.py with the fixed reference implementation.
# Usage (from repo root): ./scripts/apply_reference_fix.sh
# Optional: ./scripts/apply_reference_fix.sh --revert  # restore broken from git

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AGENT_DIR="${ROOT}/demo/research-agent/src"
BROKEN="${AGENT_DIR}/research_agent.py"
FIXED="${AGENT_DIR}/research_agent_fixed.py"
BACKUP="${AGENT_DIR}/research_agent.py.broken.bak"
# Serialize apply/revert across concurrent agents (macOS has no flock(1)).
LOCK_DIR="${ROOT}/demo/research-agent/.archon_agent.lock.d"

if [[ ! -f "${FIXED}" ]]; then
  echo "error: missing fixed agent at ${FIXED}" >&2
  exit 1
fi

acquire_lock() {
  # Parent (e.g. pytest) may already hold the lock across apply→verify.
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
  # Explicit paths — find -exec rm -rf can miss entries while traversing.
  rm -rf \
    "${AGENT_DIR}/__pycache__" \
    "${ROOT}/demo/research-agent/tests/__pycache__" \
    "${ROOT}/demo/research-agent/tests/archon/__pycache__" \
    2>/dev/null || true
  find "${ROOT}/demo/research-agent" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
  find "${ROOT}/demo/research-agent" -type f -name '*.pyc' -delete 2>/dev/null || true
}

acquire_lock

if [[ "${1:-}" == "--revert" ]]; then
  # Prefer git HEAD (authoritative broken baseline). A stale .broken.bak can
  # accidentally contain the fixed agent if apply was run twice.
  if git -C "${ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && git -C "${ROOT}" cat-file -e "HEAD:demo/research-agent/src/research_agent.py" 2>/dev/null; then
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

# Only snapshot a backup when the current file looks like the broken baseline.
if grep -q 'BROKEN offline research agent' "${BROKEN}" 2>/dev/null; then
  cp "${BROKEN}" "${BACKUP}"
else
  echo "warning: ${BROKEN} does not look broken — not overwriting ${BACKUP}" >&2
fi
# cp may preserve FIXED's older mtime (macOS); touch so bytecode caches invalidate.
cp "${FIXED}" "${BROKEN}"
touch "${BROKEN}"
clear_pycache
echo "applied reference fix: ${FIXED} -> ${BROKEN}"
echo "backup saved at ${BACKUP}"
echo "revert with: $0 --revert"
