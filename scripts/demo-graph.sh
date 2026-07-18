#!/usr/bin/env bash
# ARCHON Graph-only money shot (<30s, offline, no Codex).
#
# Reset broken router → diagnose/recommend/contract → show pattern=graph
# → verify RED → apply_reference_fix_graph → verify GREEN → revert (unless --keep-fixed).
#
# ALWAYS uses .venv/bin/archon — never bare `archon`.
#
# Usage:
#   ./scripts/demo-graph.sh
#   ./scripts/demo-graph.sh --keep-fixed
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export PATH="${ROOT}/.venv/bin:${PATH}"

ARCHON="${ROOT}/.venv/bin/archon"
DEMO_DIR="demo/router-agent"
AGENT_REL="${DEMO_DIR}/src/router_agent.py"
FIXED_REL="${DEMO_DIR}/src/router_agent_fixed.py"
CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
PROMPT_PATH="${DEMO_DIR}/codex_prompt.md"
PROBLEM='My router agent uses the wrong API and routes to the wrong tool for weather and news.'
KEEP_FIXED=0
FINAL_RC=1

for arg in "$@"; do
  case "$arg" in
    --keep-fixed) KEEP_FIXED=1 ;;
    -h|--help)
      sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown flag: $arg (try --keep-fixed)" >&2
      exit 2
      ;;
  esac
done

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
}

reset_broken() {
  banner "1/7  Reset → broken router agent"
  [[ -f "${AGENT_REL}" ]] || die "missing ${AGENT_REL}"
  [[ -f "${FIXED_REL}" ]] || die "missing ${FIXED_REL}"
  [[ -x "${ROOT}/scripts/apply_reference_fix_graph.sh" ]] \
    || die "missing scripts/apply_reference_fix_graph.sh"

  rm -f "${DEMO_DIR}/src/router_agent.py.broken.bak"
  if git -C "${ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && git -C "${ROOT}" cat-file -e "HEAD:${AGENT_REL}" 2>/dev/null; then
    git -C "${ROOT}" checkout -- "${AGENT_REL}"
    echo "Restored ${AGENT_REL} from git HEAD (broken baseline)"
  else
    # First commit may not have HEAD object yet — restore from backup or fixed marker.
    if [[ -f "${DEMO_DIR}/src/router_agent.py.broken.bak" ]]; then
      cp "${DEMO_DIR}/src/router_agent.py.broken.bak" "${AGENT_REL}"
    fi
    "${ROOT}/scripts/apply_reference_fix_graph.sh" --revert 2>/dev/null || true
  fi

  # If still not broken (e.g. never committed), re-copy from a known broken template
  # by ensuring BROKEN docstring is present — apply script --revert may fail pre-commit.
  if ! grep -q 'BROKEN offline router agent' "${AGENT_REL}" 2>/dev/null; then
    # Reconstruct broken from git-less working tree: the shipped file should be broken.
    die "${AGENT_REL} is not the broken baseline — restore BROKEN router_agent.py"
  fi

  find "${DEMO_DIR}" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
  find "${DEMO_DIR}" -type f -name '*.pyc' -delete 2>/dev/null || true
  echo "Broken agent ready at ${AGENT_REL}"
}

run_diagnose() {
  banner "2/7  diagnose"
  "${ARCHON}" diagnose "${PROBLEM}" --repo "${DEMO_DIR}"
}

run_recommend() {
  banner "3/7  recommend (must be graph)"
  local out
  out="$("${ARCHON}" recommend "${PROBLEM}" --repo "${DEMO_DIR}")"
  echo "${out}"
  echo "${out}" | grep -q '"pattern": "graph"' \
    || die "expected pattern=graph — got something else (do not break loop triple-test)"
}

run_contract() {
  banner "4/7  contract"
  (
    cd "${DEMO_DIR}"
    "${ARCHON}" contract "${PROBLEM}" --repo .
  )
  [[ -f "${CONTRACT_PATH}" ]] || die "missing ${CONTRACT_PATH}"
  [[ -f "${PROMPT_PATH}" ]] || die "missing ${PROMPT_PATH}"
  echo "Wrote ${CONTRACT_PATH}"
  echo "Wrote ${PROMPT_PATH}"
}

run_verify_red() {
  banner "5/7  verify RED (broken misrouting)"
  set +e
  local out
  out="$("${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}" 2>&1)"
  local rc=$?
  set -e
  echo "${out}"
  echo "${out}" | grep -q '"verdict": "fail"' \
    || die "expected verify fail on broken agent"
  [[ "${rc}" -ne 0 ]] || die "expected non-zero exit on red verify"
}

apply_fix() {
  banner "6/7  apply reference graph fix"
  "${ROOT}/scripts/apply_reference_fix_graph.sh"
  grep -q 'FIXED offline router agent' "${AGENT_REL}" \
    || die "reference fix did not replace broken agent"
}

run_verify_green() {
  banner "7/7  verify GREEN"
  set +e
  local out
  out="$("${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}" 2>&1)"
  local rc=$?
  set -e
  echo "${out}"
  echo "${out}" | grep -q '"verdict": "pass"' \
    || die "expected verify pass after reference fix"
  [[ "${rc}" -eq 0 ]] || die "expected exit 0 on green verify"
  FINAL_RC=0
}

cleanup() {
  if [[ "${KEEP_FIXED}" -eq 1 ]]; then
    echo "Leaving fixed agent in place (--keep-fixed)."
    return
  fi
  banner "Cleanup → restore broken baseline"
  "${ROOT}/scripts/apply_reference_fix_graph.sh" --revert 2>/dev/null || true
  if git -C "${ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && git -C "${ROOT}" cat-file -e "HEAD:${AGENT_REL}" 2>/dev/null; then
    git -C "${ROOT}" checkout -- "${AGENT_REL}"
  fi
  # If revert left fixed content, rewrite is handled after first commit;
  # for pre-commit runs, restore from .broken.bak if present.
  if ! grep -q 'BROKEN offline router agent' "${AGENT_REL}" 2>/dev/null; then
    if [[ -f "${DEMO_DIR}/src/router_agent.py.broken.bak" ]]; then
      cp "${DEMO_DIR}/src/router_agent.py.broken.bak" "${AGENT_REL}"
    fi
  fi
}

ensure_venv_archon
reset_broken
run_diagnose
run_recommend
run_contract
run_verify_red
apply_fix
run_verify_green
cleanup

banner "DONE — graph demo"
echo "pattern: graph"
echo "contract: ${CONTRACT_PATH}"
echo "prompt:   ${PROMPT_PATH}"
echo "command:  ./scripts/demo-graph.sh"
exit "${FINAL_RC}"
