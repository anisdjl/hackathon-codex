#!/usr/bin/env bash
# ARCHON demo — recordable end-to-end loop for the jury video.
# Reset broken agent → optional Codex → Archon diagnose/recommend/contract/verify → verdict.
#
# ALWAYS uses .venv/bin/archon — never bare `archon` (stale /opt/anaconda3 install).
#
# Plan B (no Codex, <30s money shot):
#   ./demo-plan-b.sh
#   ./demo.sh --plan-b
#   ARCHON_FORCE_PLAN_B=1 ./demo.sh
#   ARCHON_SKIP_CODEX=1 ./demo.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

# Prefer repo venv archon over any stale global binary (e.g. /opt/anaconda3).
export PATH="${ROOT}/.venv/bin:${PATH}"

# Delegate Plan B to the dedicated money-shot script (does not block Codex track).
PLAN_B_ARGS=()
for arg in "$@"; do
  case "$arg" in
    --plan-b|--force-plan-b)
      export ARCHON_FORCE_PLAN_B=1
      ;;
    --keep-fixed)
      PLAN_B_ARGS+=(--keep-fixed)
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./demo.sh [--plan-b] [--keep-fixed]

  (default)     Try Codex if on PATH; else Plan B fallback
  --plan-b      Skip Codex — run demo-plan-b.sh money shot
  --keep-fixed  With Plan B: leave reference-fix applied

Env: ARCHON_FORCE_PLAN_B=1 | ARCHON_SKIP_CODEX=1 | ARCHON_CODEX_TIMEOUT=300
EOF
      exit 0
      ;;
  esac
done

if [[ "${ARCHON_FORCE_PLAN_B:-0}" == "1" ]] || [[ "${ARCHON_SKIP_CODEX:-0}" == "1" ]]; then
  exec "${ROOT}/demo-plan-b.sh" "${PLAN_B_ARGS[@]+"${PLAN_B_ARGS[@]}"}"
fi

ARCHON="${ROOT}/.venv/bin/archon"
DEMO_DIR="demo/research-agent"
AGENT_REL="${DEMO_DIR}/src/research_agent.py"
FIXED_REL="${DEMO_DIR}/src/research_agent_fixed.py"
BACKUP_REL="${DEMO_DIR}/src/research_agent.py.broken.bak"
CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
PROBLEM='My research agent makes up unsupported claims. Fix it.'
CODEX_TIMEOUT="${ARCHON_CODEX_TIMEOUT:-300}"
# ARCHON_RUN_CODEX=1 → attempt codex exec; default still tries if codex is on PATH
# unless ARCHON_FORCE_PLAN_B / ARCHON_SKIP_CODEX is set.
MODE="archon_only"
FINAL_RC=1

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
  # Guard against accidentally picking up a stale global binary later in the script.
  if command -v archon >/dev/null 2>&1; then
    local on_path
    on_path="$(command -v archon)"
    if [[ "${on_path}" != "${ARCHON}" ]]; then
      echo "(note: ignoring PATH archon at ${on_path} — stale installs must not be used)"
    fi
  fi
}

# Soft timeout without requiring GNU timeout (macOS-friendly).
run_with_timeout() {
  local secs="$1"
  shift
  "$@" &
  local pid=$!
  (
    sleep "$secs"
    if kill -0 "$pid" 2>/dev/null; then
      echo "(timeout ${secs}s — stopping process ${pid})" >&2
      kill "$pid" 2>/dev/null || true
      sleep 1
      kill -9 "$pid" 2>/dev/null || true
    fi
  ) &
  local watcher=$!
  set +e
  wait "$pid"
  local rc=$?
  set -e
  kill "$watcher" 2>/dev/null || true
  wait "$watcher" 2>/dev/null || true
  return "$rc"
}

reset_broken() {
  banner "1/6  Reset demo → broken research agent"
  [[ -f "${AGENT_REL}" ]] || die "missing ${AGENT_REL}"
  [[ -f "${FIXED_REL}" ]] || die "missing ${FIXED_REL} (Plan B needs it)"

  if [[ -x "${ROOT}/scripts/apply_reference_fix.sh" ]] && [[ -f "${BACKUP_REL}" ]]; then
    "${ROOT}/scripts/apply_reference_fix.sh" --revert || true
  elif git rev-parse --verify HEAD >/dev/null 2>&1 && git cat-file -e "HEAD:${AGENT_REL}" 2>/dev/null; then
    git show "HEAD:${AGENT_REL}" > "${AGENT_REL}"
    echo "Restored ${AGENT_REL} from HEAD"
  else
    echo "Assuming ${AGENT_REL} is already the broken baseline (no backup / no git object yet)"
  fi

  if [[ -f integration/AGENTS.md ]]; then
    cp -f integration/AGENTS.md "${DEMO_DIR}/AGENTS.md"
  fi
  find "${DEMO_DIR}" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
  echo "Broken agent ready at ${AGENT_REL}"
}

emit_archon_steps() {
  banner "2/6  Archon diagnose → recommend → contract"
  echo "→ ${ARCHON} diagnose"
  "${ARCHON}" diagnose "${PROBLEM}" --repo "${DEMO_DIR}"
  echo ""
  echo "→ ${ARCHON} recommend"
  "${ARCHON}" recommend "${PROBLEM}" --repo "${DEMO_DIR}"
  echo ""
  echo "→ ${ARCHON} contract"
  set +e
  "${ARCHON}" contract "${PROBLEM}" --repo "${DEMO_DIR}" --output "${CONTRACT_PATH}" >/dev/null 2>&1
  local rc=$?
  set -e
  if [[ "$rc" -ne 0 ]]; then
    (cd "${DEMO_DIR}" && "${ARCHON}" contract "${PROBLEM}" --repo . >/dev/null)
    if [[ -f "${DEMO_DIR}/archon_contract.json" ]]; then
      CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
    elif [[ -f archon_contract.json ]]; then
      mv -f archon_contract.json "${DEMO_DIR}/archon_contract.json"
      CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
    fi
  fi
  [[ -f "${CONTRACT_PATH}" ]] || die "contract file not written — is Phase 1 brain installed?"
  echo "Wrote ${CONTRACT_PATH}"
  if [[ -f "${DEMO_DIR}/codex_prompt.md" ]]; then
    echo "Also present: ${DEMO_DIR}/codex_prompt.md"
  elif [[ -f codex_prompt.md ]]; then
    mv -f codex_prompt.md "${DEMO_DIR}/codex_prompt.md"
    echo "Also present: ${DEMO_DIR}/codex_prompt.md"
  fi
}

verify_expect_red() {
  banner "3/6  Verify on broken agent (expect RED)"
  set +e
  "${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}"
  local rc=$?
  set -e
  if [[ "$rc" -eq 0 ]]; then
    echo "(warning: expected fail on broken agent, got pass — continuing)"
  else
    echo "Broken baseline confirmed (verify exit ${rc})."
  fi
}

apply_plan_b() {
  banner "Plan B — apply reference-fix agent file"
  [[ -x "${ROOT}/scripts/apply_reference_fix.sh" ]] \
    || die "scripts/apply_reference_fix.sh missing"
  "${ROOT}/scripts/apply_reference_fix.sh"
  find "${DEMO_DIR}/src" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
  MODE="plan_b"
}

try_codex_or_plan_b() {
  banner "4/6  Implement (Codex or Plan B)"

  if [[ "${ARCHON_FORCE_PLAN_B:-0}" == "1" ]] || [[ "${ARCHON_SKIP_CODEX:-0}" == "1" ]]; then
    echo "Plan B forced via env → skipping Codex"
    apply_plan_b
    return
  fi

  if ! command -v codex >/dev/null 2>&1; then
    echo "codex not on PATH → Plan B (documented fallback)"
    apply_plan_b
    return
  fi

  MODE="codex"
  echo "Codex found: $(command -v codex)"
  echo "archon on PATH: $(command -v archon)"
  echo "Running: codex exec (timeout ${CODEX_TIMEOUT}s) in ${DEMO_DIR}"
  echo "Prompt: ${PROBLEM}"
  # Codex CLI 0.144.x: --dangerously-bypass-approvals-and-sandbox (not --full-auto).
  # Inherit PATH so child shells resolve .venv/bin/archon from AGENTS.md instructions.
  set +e
  run_with_timeout "${CODEX_TIMEOUT}" \
    env PATH="${ROOT}/.venv/bin:${PATH}" \
    codex exec \
      --ephemeral \
      --dangerously-bypass-approvals-and-sandbox \
      -C "${ROOT}/${DEMO_DIR}" \
      "${PROBLEM}"
  local rc=$?
  set -e
  if [[ "$rc" -ne 0 ]]; then
    echo "Codex exited ${rc} (or timed out) → falling back to Plan B"
    apply_plan_b
  else
    echo "Codex finished (exit 0)."
  fi
}

final_verify() {
  banner "5/6  Final verify → verdict"
  set +e
  local out
  out="$("${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}" 2>&1)"
  FINAL_RC=$?
  set -e
  echo "${out}"
  echo ""
  echo "────────────────────────────────────────────────────────────"
  if [[ "${FINAL_RC}" -eq 0 ]]; then
    echo " VERDICT: PASS  (mode=${MODE})"
  else
    echo " VERDICT: FAIL  (mode=${MODE}, exit=${FINAL_RC})"
  fi
  echo "────────────────────────────────────────────────────────────"
  if [[ -x "${ROOT}/.venv/bin/python" ]]; then
    echo "${out}" | "${ROOT}/.venv/bin/python" -c '
import json, sys
raw = sys.stdin.read()
start = raw.find("{")
if start < 0:
    sys.exit(0)
try:
    data = json.loads(raw[start:])
except Exception:
    sys.exit(0)
print(f" verdict={data.get("verdict")!r}  coverage={data.get("measured_coverage")!r}")
' 2>/dev/null || true
  fi
}

banner "6/6  ARCHON demo"
echo "Repo: ${ROOT}"
ensure_venv_archon
reset_broken
emit_archon_steps
verify_expect_red
try_codex_or_plan_b
final_verify

exit "${FINAL_RC}"
