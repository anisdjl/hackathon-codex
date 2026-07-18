#!/usr/bin/env bash
# ARCHON Graph demo via Codex (no OpenRouter).
#
# Reset broken router-agent → Codex (gpt-5.5) runs Archon loop → archon verify.
# Proven flags: --ephemeral --dangerously-bypass-approvals-and-sandbox -m gpt-5.5
# (see logs/codex_autonomous_run*.log, HACKATHON_REPORT.json).
#
# Usage (from repo root):
#   ./scripts/demo-graph-codex.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export PATH="${ROOT}/.venv/bin:${PATH}"

ARCHON="${ROOT}/.venv/bin/archon"
DEMO_DIR="${ROOT}/demo/router-agent"
AGENT_REL="demo/router-agent/src/router_agent.py"
CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
PROBLEM='My router agent uses the wrong API and routes to the wrong tool for weather and news. Fix it using the Archon loop in AGENTS.md.'
CODEX_TIMEOUT="${ARCHON_CODEX_TIMEOUT:-600}"

banner() {
  echo ""
  echo "════════════════════════════════════════════════════════════"
  echo " $*"
  echo "════════════════════════════════════════════════════════════"
}

die() {
  echo "ERROR: $*" >&2
  exit 1
}

ensure_venv_archon() {
  if [[ ! -x "${ARCHON}" ]]; then
    banner "Creating .venv + installing Archon (pip install -e .)"
    if command -v python3.12 >/dev/null 2>&1; then
      python3.12 -m venv "${ROOT}/.venv"
    else
      die "python3.12 required — install Python 3.12 then re-run"
    fi
    "${ROOT}/.venv/bin/python" -m pip install -U pip >/dev/null
    "${ROOT}/.venv/bin/pip" install -e "${ROOT}" >/dev/null
  fi
  [[ -x "${ARCHON}" ]] || die "missing ${ARCHON} after install"
  echo "Using: ${ARCHON}"
  echo "PATH archon: $(command -v archon)"
}

reset_broken() {
  banner "1/3  Reset → broken router agent"
  [[ -x "${ROOT}/scripts/apply_reference_fix_graph.sh" ]] \
    || die "missing scripts/apply_reference_fix_graph.sh"

  "${ROOT}/scripts/apply_reference_fix_graph.sh" --revert 2>/dev/null || true

  if git -C "${ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && git -C "${ROOT}" cat-file -e "HEAD:${AGENT_REL}" 2>/dev/null; then
    git -C "${ROOT}" checkout -- "${AGENT_REL}"
    echo "Restored ${AGENT_REL} from git HEAD (broken baseline)"
  fi

  grep -q 'BROKEN offline router agent' "${ROOT}/${AGENT_REL}" 2>/dev/null \
    || die "${AGENT_REL} is not the broken baseline — restore BROKEN router_agent.py"

  find "${DEMO_DIR}" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
  find "${DEMO_DIR}" -type f -name '*.pyc' -delete 2>/dev/null || true
  echo "Broken agent ready at ${AGENT_REL}"
}

run_codex() {
  banner "2/3  Codex exec (gpt-5.5) — Archon loop"
  command -v codex >/dev/null 2>&1 || die "codex not on PATH — install Codex CLI and log in (ChatGPT)"

  echo "codex: $(command -v codex)"
  echo "model: gpt-5.5"
  echo "cwd:   ${DEMO_DIR}"
  echo "prompt: ${PROBLEM}"
  echo "timeout: ${CODEX_TIMEOUT}s"
  echo ""
  echo "Note: OpenRouter is NOT used. Codex is the only LLM."
  echo ""

  # Codex CLI 0.144.x: --dangerously-bypass-approvals-and-sandbox (not --full-auto).
  # --ephemeral matched autonomous green runs in logs/.
  set +e
  if command -v timeout >/dev/null 2>&1; then
    timeout "${CODEX_TIMEOUT}" \
      env PATH="${ROOT}/.venv/bin:${PATH}" \
      codex exec \
        --ephemeral \
        --dangerously-bypass-approvals-and-sandbox \
        -m gpt-5.5 \
        -C "${DEMO_DIR}" \
        "${PROBLEM}"
  elif command -v gtimeout >/dev/null 2>&1; then
    gtimeout "${CODEX_TIMEOUT}" \
      env PATH="${ROOT}/.venv/bin:${PATH}" \
      codex exec \
        --ephemeral \
        --dangerously-bypass-approvals-and-sandbox \
        -m gpt-5.5 \
        -C "${DEMO_DIR}" \
        "${PROBLEM}"
  else
    env PATH="${ROOT}/.venv/bin:${PATH}" \
      codex exec \
        --ephemeral \
        --dangerously-bypass-approvals-and-sandbox \
        -m gpt-5.5 \
        -C "${DEMO_DIR}" \
        "${PROBLEM}"
  fi
  local rc=$?
  set -e
  if [[ "${rc}" -ne 0 ]]; then
    die "Codex exited ${rc} (or timed out). Fix PATH / login / model, then retry."
  fi
  echo "Codex finished (exit 0)."
}

run_verify() {
  banner "3/3  archon verify"
  [[ -f "${CONTRACT_PATH}" ]] || die "missing ${CONTRACT_PATH} — Codex must run archon contract first"

  set +e
  local out
  out="$("${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}" 2>&1)"
  local rc=$?
  set -e
  echo "${out}"
  echo ""
  if [[ "${rc}" -eq 0 ]] && echo "${out}" | grep -q '"verdict": "pass"'; then
    echo "VERDICT: PASS (Codex-native graph demo)"
    return 0
  fi
  echo "VERDICT: FAIL (exit ${rc}) — iterate: re-run Codex or fix per_criterion"
  return 1
}

ensure_venv_archon
reset_broken
run_codex
run_verify
rc=$?

banner "DONE — Codex-native graph demo"
echo "docs:    docs/CODEX_NATIVE.md"
echo "command: ./scripts/demo-graph-codex.sh"
exit "${rc}"
