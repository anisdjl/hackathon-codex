#!/usr/bin/env bash
# ARCHON Plan B — jury money-shot WITHOUT Codex (<30s).
#
# Reset broken → diagnose/recommend/contract → show loop + rejected prompt/graph
# → verify RED → apply_reference_fix → verify GREEN → print JSON + codex_prompt.md
# → revert broken (unless --keep-fixed).
#
# ALWAYS uses .venv/bin/archon — never bare `archon` (stale /opt/anaconda3 install).
#
# Usage:
#   ./demo-plan-b.sh              # money shot, leave agent broken at end
#   ./demo-plan-b.sh --keep-fixed # leave reference-fix applied
#   ARCHON_FORCE_PLAN_B=1 ./demo.sh   # same path via demo.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

export PATH="${ROOT}/.venv/bin:${PATH}"

ARCHON="${ROOT}/.venv/bin/archon"
DEMO_DIR="demo/research-agent"
AGENT_REL="${DEMO_DIR}/src/research_agent.py"
FIXED_REL="${DEMO_DIR}/src/research_agent_fixed.py"
CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
PROMPT_PATH="${DEMO_DIR}/codex_prompt.md"
PROBLEM='My research agent makes up unsupported claims. Fix it.'
KEEP_FIXED=0
FINAL_RC=1
VERIFY_GREEN_JSON=""

for arg in "$@"; do
  case "$arg" in
    --keep-fixed) KEEP_FIXED=1 ;;
    -h|--help)
      sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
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
  echo "PATH head: ${PATH%%:*}"
}

reset_broken() {
  banner "1/7  Reset → broken research agent"
  [[ -f "${AGENT_REL}" ]] || die "missing ${AGENT_REL}"
  [[ -f "${FIXED_REL}" ]] || die "missing ${FIXED_REL}"
  [[ -x "${ROOT}/scripts/apply_reference_fix.sh" ]] \
    || die "missing scripts/apply_reference_fix.sh"

  # Prefer git HEAD over .broken.bak — a polluted backup can leave the "fixed"
  # agent in place and turn the expected RED verify into a false GREEN.
  rm -f "${DEMO_DIR}/src/research_agent.py.broken.bak"
  if git -C "${ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    && git -C "${ROOT}" cat-file -e "HEAD:${AGENT_REL}" 2>/dev/null; then
    git -C "${ROOT}" checkout -- "${AGENT_REL}"
    echo "Restored ${AGENT_REL} from git HEAD (broken baseline)"
  else
    "${ROOT}/scripts/apply_reference_fix.sh" --revert || true
  fi
  if [[ -f integration/AGENTS.md ]]; then
    cp -f integration/AGENTS.md "${DEMO_DIR}/AGENTS.md"
  fi
  find "${DEMO_DIR}" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
  find "${DEMO_DIR}" -type f -name '*.pyc' -delete 2>/dev/null || true
  # Sanity: broken docstring must be present
  if ! grep -q 'BROKEN offline research agent' "${AGENT_REL}"; then
    die "${AGENT_REL} is not the broken baseline after reset"
  fi
  echo "Broken agent ready at ${AGENT_REL}"
}

highlight_recommend() {
  # Annotate the decision branch for the jury video (loop wins; prompt/graph rejected).
  "${ROOT}/.venv/bin/python" -c '
import json, sys
data = json.load(sys.stdin)
pat = data.get("pattern")
print(f"→ DECISION: architecture = {pat!r}")
if pat != "loop":
    print(f"WARNING: expected pattern \"loop\", got {pat!r}", file=sys.stderr)
    sys.exit(1)
rejected = {r.get("pattern"): r.get("reason", "") for r in data.get("rejected_alternatives") or []}
for name in ("prompt", "graph"):
    if name in rejected:
        print(f"→ REJECTED: {name} — {rejected[name]}")
    else:
        print(f"WARNING: expected rejected_alternatives to include {name!r}", file=sys.stderr)
        sys.exit(1)
print("→ selection_trace:")
for line in data.get("selection_trace") or []:
    print(f"   {line}")
'
}

emit_archon_steps() {
  banner "2/7  Archon diagnose → recommend → contract"
  echo "Problem: ${PROBLEM}"
  echo ""
  echo "→ ${ARCHON} diagnose"
  "${ARCHON}" diagnose "${PROBLEM}" --repo "${DEMO_DIR}"
  echo ""
  echo "→ ${ARCHON} recommend"
  local rec_json
  rec_json="$("${ARCHON}" recommend "${PROBLEM}" --repo "${DEMO_DIR}")"
  echo "${rec_json}"
  echo ""
  echo "${rec_json}" | highlight_recommend
  echo ""
  echo "→ ${ARCHON} contract"
  # Write both artifacts into the demo repo (perfect prompt path for the money shot).
  (cd "${DEMO_DIR}" && "${ARCHON}" contract "${PROBLEM}" --repo . \
    --output archon_contract.json \
    --prompt-output codex_prompt.md >/dev/null)
  CONTRACT_PATH="${DEMO_DIR}/archon_contract.json"
  PROMPT_PATH="${DEMO_DIR}/codex_prompt.md"
  [[ -f "${CONTRACT_PATH}" ]] || die "missing ${CONTRACT_PATH}"
  [[ -f "${PROMPT_PATH}" ]] || die "missing ${PROMPT_PATH}"
  echo "Wrote ${CONTRACT_PATH}"
  echo "Wrote ${PROMPT_PATH}"
}

verify_expect_red() {
  banner "3/7  Verify on broken agent (expect RED)"
  set +e
  local out
  out="$("${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}" 2>&1)"
  local rc=$?
  set -e
  echo "${out}"
  if [[ "$rc" -eq 0 ]]; then
    die "expected RED on broken agent, got PASS (exit 0)"
  fi
  echo "Broken baseline confirmed RED (verify exit ${rc})."
}

apply_plan_b() {
  banner "4/7  Plan B — apply reference-fix agent"
  "${ROOT}/scripts/apply_reference_fix.sh"
  find "${DEMO_DIR}" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
  find "${DEMO_DIR}" -type f -name '*.pyc' -delete 2>/dev/null || true
  # Guard against races / polluted copies — verify must see the fixed file.
  if ! grep -q 'FIXED offline research agent' "${AGENT_REL}"; then
    die "after apply_reference_fix, ${AGENT_REL} is not the fixed agent"
  fi
  if grep -q '_INVENTED_CLAIMS' "${AGENT_REL}"; then
    die "after apply_reference_fix, ${AGENT_REL} still contains _INVENTED_CLAIMS"
  fi
  echo "Confirmed fixed agent on disk at ${AGENT_REL}"
}

verify_expect_green() {
  banner "5/7  Verify on reference-fix (expect GREEN)"
  set +e
  VERIFY_GREEN_JSON="$("${ARCHON}" verify "${CONTRACT_PATH}" --repo "${DEMO_DIR}" 2>&1)"
  FINAL_RC=$?
  set -e
  echo "${VERIFY_GREEN_JSON}"
  if [[ "${FINAL_RC}" -ne 0 ]]; then
    die "expected GREEN on reference-fix, got exit ${FINAL_RC}"
  fi
  echo "Reference-fix confirmed GREEN."
}

print_money_shot() {
  banner "6/7  MONEY SHOT — green JSON + perfect prompt"
  echo "${VERIFY_GREEN_JSON}"
  echo ""
  echo "────────────────────────────────────────────────────────────"
  echo " VERDICT: PASS  (mode=plan_b)"
  echo " green JSON above ← archon verify"
  echo " perfect prompt → ${ROOT}/${PROMPT_PATH}"
  echo "────────────────────────────────────────────────────────────"
  if [[ -x "${ROOT}/.venv/bin/python" ]]; then
    echo "${VERIFY_GREEN_JSON}" | "${ROOT}/.venv/bin/python" -c '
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

revert_or_keep() {
  banner "7/7  Cleanup"
  if [[ "${KEEP_FIXED}" -eq 1 ]]; then
    echo "Leaving reference-fix applied (--keep-fixed)."
    echo "Revert later: ./scripts/apply_reference_fix.sh --revert"
  else
    "${ROOT}/scripts/apply_reference_fix.sh" --revert
    echo "Reverted to broken baseline (demo repo ready for next take)."
  fi
}

banner "ARCHON Plan B demo (no Codex)"
echo "Repo: ${ROOT}"
ensure_venv_archon
reset_broken
emit_archon_steps
verify_expect_red
apply_plan_b
verify_expect_green
print_money_shot
revert_or_keep

echo ""
echo "Plan B money shot complete (exit ${FINAL_RC})."
echo "Tip for video: ./demo-plan-b.sh   # ~<30s, no Codex"
exit "${FINAL_RC}"
