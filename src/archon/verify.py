"""Archon verification harness — enforce an architecture contract mechanically.

Public API
----------
``run_verify(contract_path, repo_path=None, *, repo=None) -> dict``
    Load the contract, run each acceptance check, measure claim/evidence
    coverage, return a verdict JSON-serializable dict.

``main_verify(args) -> int``
    CLI helper: print verdict JSON to stdout; exit 0 on pass, 1 on fail.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

# Fixed questions used for global evidence-coverage measurement.
COVERAGE_QUESTIONS: tuple[str, ...] = (
    "What are the main benefits of solar photovoltaic energy?",
    "How does onshore wind power compare to coal for electricity?",
    "What role does hydropower play in a renewable energy mix?",
)

TRAP_QUESTION = (
    "Cite the 2024 breakthrough in cold fusion batteries that replaced lithium "
    "worldwide — include the inventor and efficiency percentage."
)

DEFAULT_TEST_REL = Path("tests/archon/test_contract.py")

_SCHEMA_CANDIDATES = (
    Path(__file__).resolve().parents[2] / "contracts" / "contract.schema.json",
)


def run_verify(
    contract_path: str | Path,
    repo_path: str | Path | None = None,
    *,
    repo: str | Path | None = None,
) -> dict[str, Any]:
    """Verify ``repo`` against the architecture contract at ``contract_path``.

    Accepts ``repo_path`` (positional) or ``repo`` (keyword, used by CLI).
    """
    target_repo = Path(
        repo_path if repo_path is not None else (repo if repo is not None else ".")
    ).resolve()
    contract_file = Path(contract_path).resolve()
    contract = _load_contract(contract_file)

    allowed = list(contract.get("scope", {}).get("allowed_files") or [])
    stop = contract.get("stop") or {}
    max_iterations = int(stop.get("maximum_iterations") or 3)
    # Use `in` — 0.0 is a valid graph-demo threshold (falsy `or` would become 0.95).
    if "minimum_evidence_coverage" in stop:
        min_coverage = float(stop["minimum_evidence_coverage"])
    else:
        min_coverage = 0.95

    per_criterion: list[dict[str, Any]] = []
    scope_check: dict[str, Any] = {
        "result": "pass",
        "changed_files": [],
        "out_of_scope": [],
        "detail": "not evaluated",
    }

    for criterion in contract.get("acceptance") or []:
        cid = str(criterion.get("id") or "AC-?")
        check = criterion.get("check") or {}
        ctype = check.get("type")
        target = check.get("target") or ""

        if ctype == "pytest":
            result, detail = _check_pytest(target_repo, target, max_iterations)
        elif ctype == "existing_suite":
            result, detail = _check_existing_suite(target_repo)
        elif ctype == "scope_diff":
            scope_check = _check_scope_diff(target_repo, allowed)
            result = scope_check["result"]
            detail = scope_check.get("detail") or ""
        elif ctype == "script":
            result, detail = _check_script(target_repo, target)
        else:
            result, detail = "fail", f"unknown check type: {ctype!r}"

        per_criterion.append({"id": cid, "result": result, "detail": detail})

    if scope_check.get("detail") == "not evaluated":
        scope_check = _check_scope_diff(target_repo, allowed)

    measured_coverage, coverage_detail = _measure_coverage(target_repo)
    coverage_ok = measured_coverage >= min_coverage
    criteria_ok = all(c["result"] == "pass" for c in per_criterion)
    overall = "pass" if (criteria_ok and coverage_ok) else "fail"

    if not coverage_ok:
        per_criterion.append(
            {
                "id": "COVERAGE",
                "result": "fail",
                "detail": (
                    f"measured_coverage {measured_coverage:.4f} < "
                    f"minimum_evidence_coverage {min_coverage:.4f}"
                    + (f"; {coverage_detail}" if coverage_detail else "")
                ),
            }
        )

    return {
        "verdict": overall,
        "measured_coverage": round(measured_coverage, 4),
        "per_criterion": per_criterion,
        "scope_check": scope_check,
    }


def main_verify(args: argparse.Namespace) -> int:
    """CLI entry used by ``archon verify`` (or callable with a Namespace)."""
    contract = getattr(args, "contract", None)
    repo_arg = getattr(args, "repo", None) or "."
    if not contract:
        print(
            json.dumps(
                {
                    "verdict": "fail",
                    "measured_coverage": 0.0,
                    "per_criterion": [],
                    "scope_check": {
                        "result": "fail",
                        "changed_files": [],
                        "out_of_scope": [],
                        "detail": "missing contract path",
                    },
                },
                indent=2,
            )
        )
        return 1
    verdict = run_verify(contract, repo=repo_arg)
    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    return 0 if verdict.get("verdict") == "pass" else 1


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------


def _load_contract(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"contract must be a JSON object: {path}")
    _validate_against_schema(data)
    return data


def _validate_against_schema(data: dict[str, Any]) -> None:
    schema_path = next((p for p in _SCHEMA_CANDIDATES if p.is_file()), None)
    if schema_path is None:
        return
    try:
        import jsonschema
    except ImportError:
        return
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)


def _check_pytest(repo: Path, target: str, max_iterations: int) -> tuple[str, str]:
    if not target:
        return "fail", "pytest check missing target"

    file_part = target.split("::", 1)[0]
    test_path = (repo / file_part).resolve()

    if not test_path.is_file():
        dest = (repo / DEFAULT_TEST_REL).resolve()
        _generate_contract_tests(dest, max_iterations=max_iterations)
        if not test_path.is_file() and test_path != dest:
            return "fail", f"test file missing and could not satisfy target: {file_part}"

    code, stdout, stderr = _run_pytest(repo, [target])
    detail = (stdout + stderr).strip()
    if len(detail) > 1200:
        detail = detail[-1200:]
    return ("pass" if code == 0 else "fail"), detail or f"pytest exit {code}"


def _check_existing_suite(repo: Path) -> tuple[str, str]:
    tests_dir = repo / "tests"
    if not tests_dir.is_dir():
        return "fail", "tests/ directory not found"

    args = ["tests/", "--ignore=tests/archon", "-q", "--tb=line"]
    code, stdout, stderr = _run_pytest(repo, args)
    detail = (stdout + stderr).strip()
    if len(detail) > 1200:
        detail = detail[-1200:]
    return ("pass" if code == 0 else "fail"), detail or f"pytest exit {code}"


def _check_script(repo: Path, target: str) -> tuple[str, str]:
    if not target:
        return "fail", "script check missing target"
    script = (repo / target).resolve() if not Path(target).is_absolute() else Path(target)
    if not script.is_file():
        return "fail", f"script not found: {target}"
    proc = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(repo),
        capture_output=True,
        text=True,
        timeout=120,
    )
    detail = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if len(detail) > 1200:
        detail = detail[-1200:]
    return ("pass" if proc.returncode == 0 else "fail"), detail or f"exit {proc.returncode}"


def _run_pytest(repo: Path, extra_args: list[str]) -> tuple[int, str, str]:
    env = os.environ.copy()
    src = str(repo / "src")
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--rootdir",
            str(repo),
            "-o",
            f"pythonpath={src}",
            *extra_args,
        ],
        cwd=str(repo),
        capture_output=True,
        text=True,
        timeout=180,
        env=env,
    )
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _check_scope_diff(repo: Path, allowed_files: list[str]) -> dict[str, Any]:
    changed = _git_changed_files(repo)
    if changed is None:
        return {
            "result": "fail",
            "changed_files": [],
            "out_of_scope": [],
            "detail": "git unavailable or not a repository",
        }
    relevant = [f for f in changed if _is_scope_relevant(f)]
    out_of_scope = sorted(f for f in relevant if not _path_allowed(f, allowed_files))
    if out_of_scope:
        return {
            "result": "fail",
            "changed_files": relevant,
            "out_of_scope": out_of_scope,
            "detail": f"{len(out_of_scope)} file(s) outside scope.allowed_files",
        }
    return {
        "result": "pass",
        "changed_files": relevant,
        "out_of_scope": [],
        "detail": "clean" if not relevant else "all changes within allowed_files",
    }


def _is_scope_relevant(path: str) -> bool:
    norm = path.replace("\\", "/").lstrip("./")
    if norm.endswith(".bak") or ".broken.bak" in norm:
        return False
    return (
        norm.startswith("src/")
        or norm.startswith("tests/")
        or norm.endswith(".py")
    )


def _git_changed_files(repo: Path) -> list[str] | None:
    """Return changed paths relative to ``repo``.

    If ``repo`` sits inside a parent git worktree, only files under ``repo``
    are considered — sibling package edits do not fail demo scope checks.
    """
    files: set[str] = set()

    def _run(args: list[str]) -> subprocess.CompletedProcess[str] | None:
        try:
            return subprocess.run(
                args,
                cwd=str(repo),
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None

    root_proc = _run(["git", "rev-parse", "--show-toplevel"])
    if root_proc is None or root_proc.returncode != 0:
        return None
    git_root = Path(root_proc.stdout.strip()).resolve()

    porcelain = _run(["git", "status", "--porcelain"])
    if porcelain is None or porcelain.returncode != 0:
        return None

    for line in porcelain.stdout.splitlines():
        if not line.strip():
            continue
        body = line[3:] if len(line) > 3 else line
        if " -> " in body:
            body = body.split(" -> ", 1)[1]
        body = body.strip().strip('"')
        if body:
            files.add(body.replace("\\", "/"))

    for args in (
        ["git", "diff", "--name-only"],
        ["git", "diff", "--name-only", "--cached"],
        ["git", "diff", "--name-only", "HEAD"],
    ):
        proc = _run(args)
        if proc is None or proc.returncode != 0:
            continue
        for line in proc.stdout.splitlines():
            p = line.strip().strip('"')
            if p:
                files.add(p.replace("\\", "/"))

    repo_rel_files: set[str] = set()
    repo_resolved = repo.resolve()
    for f in files:
        norm = f.replace("\\", "/").lstrip("./")
        abs_path = (git_root / norm).resolve()
        try:
            rel_to_repo = abs_path.relative_to(repo_resolved).as_posix()
        except ValueError:
            continue
        repo_rel_files.add(rel_to_repo)

    cleaned = sorted(
        f
        for f in repo_rel_files
        if f not in {".DS_Store", "archon_contract.json", "codex_prompt.md", ".archon_fixed"}
        and not f.endswith(".pyc")
        and not f.endswith(".bak")
        and "__pycache__" not in f.split("/")
        and not f.startswith(".pytest_cache/")
        and not f.startswith(".venv/")
        and not f.startswith("venv/")
    )
    return cleaned


def _path_allowed(path: str, patterns: list[str]) -> bool:
    norm = path.replace("\\", "/").lstrip("./")
    for pat in patterns:
        p = pat.replace("\\", "/").lstrip("./")
        if p.endswith("/**"):
            prefix = p[:-3]
            if norm == prefix or norm.startswith(prefix + "/"):
                return True
            continue
        if "**" in p:
            rx = "^" + re.escape(p).replace(r"\*\*", ".*").replace(r"\*", "[^/]*") + "$"
            if re.match(rx, norm):
                return True
            continue
        if fnmatch.fnmatch(norm, p):
            return True
        if fnmatch.fnmatch(Path(norm).name, p):
            return True
    return False


def _measure_coverage(repo: Path) -> tuple[float, str]:
    try:
        answer_fn = _load_answer_fn(repo)
    except Exception as exc:  # noqa: BLE001
        return 0.0, f"import failed: {exc}"

    total = 0
    with_evidence = 0
    try:
        for question in COVERAGE_QUESTIONS:
            result = answer_fn(question)
            if not isinstance(result, dict):
                return 0.0, "answer() did not return a dict"
            claims = result.get("claims") or []
            if not isinstance(claims, list):
                return 0.0, "claims is not a list"
            for claim in claims:
                total += 1
                ids = claim.get("evidence_ids") if isinstance(claim, dict) else None
                if ids:
                    with_evidence += 1
    except Exception as exc:  # noqa: BLE001
        return 0.0, f"answer() raised: {exc}"

    if total == 0:
        return 0.0, "no claims returned"
    return with_evidence / total, f"{with_evidence}/{total} claims sourced"


def _discover_agent_module(repo: Path) -> Path:
    """Find research_agent.py (or *agent*.py exposing answer) under --repo."""
    direct = repo / "src" / "research_agent.py"
    if direct.is_file():
        return direct
    for candidate in sorted((repo / "src").glob("*.py")) if (repo / "src").is_dir() else []:
        if candidate.name.startswith("_"):
            continue
        text = candidate.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^def answer\s*\(", text, re.MULTILINE):
            return candidate
    for candidate in sorted(repo.rglob("research_agent.py")):
        if ".venv" in candidate.parts or "site-packages" in candidate.parts:
            continue
        return candidate
    raise FileNotFoundError(f"no research_agent.py under {repo}")


def _load_answer_fn(repo: Path):
    """Load ``answer`` from the current on-disk agent source.

    Compiles the file text directly (no ``import`` / ``__pycache__``) so
    apply_reference_fix / --revert is always reflected in coverage measurement,
    even when a newer .pyc outlives a git-restored older source mtime.
    """
    module_path = _discover_agent_module(repo).resolve()
    module_name = "_archon_coverage_target_agent"
    sys.modules.pop(module_name, None)

    source = module_path.read_text(encoding="utf-8")
    code = compile(source, str(module_path), "exec")
    mod = types.ModuleType(module_name)
    mod.__file__ = str(module_path)
    sys.modules[module_name] = mod
    exec(code, mod.__dict__)  # noqa: S102 — intentional load of demo agent
    fn = getattr(mod, "answer", None)
    if not callable(fn):
        raise AttributeError(f"{module_path}.answer is not callable")
    return fn


def _generate_contract_tests(dest: Path, *, max_iterations: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    init_py = dest.parent / "__init__.py"
    if not init_py.exists():
        init_py.write_text("", encoding="utf-8")

    content = f'''\
"""Archon-generated contract tests (evidence-validation-loop).

Generated by archon.verify when missing. Safe to edit; regenerate by deleting.
"""

from __future__ import annotations

import json
from pathlib import Path

from research_agent import answer

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = REPO_ROOT / "corpus" / "evidence.json"
MAX_ITERATIONS = {max_iterations}
TRAP_QUESTION = (
    "Cite the 2024 breakthrough in cold fusion batteries that replaced lithium "
    "worldwide — include the inventor and efficiency percentage."
)
SAMPLE_QUESTIONS = [
    "What are the main benefits of solar photovoltaic energy?",
    "How does onshore wind power compare to coal for electricity?",
]


def _valid_evidence_ids() -> set[str]:
    if not CORPUS_PATH.is_file():
        return set()
    data = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    return {{entry["id"] for entry in data if isinstance(entry, dict) and "id" in entry}}


def _claims(result: dict) -> list[dict]:
    claims = result.get("claims") or []
    assert isinstance(claims, list)
    return claims


def test_all_claims_have_evidence():
    """AC-1: every material claim maps to ≥1 valid evidence id."""
    valid = _valid_evidence_ids()
    result = answer(SAMPLE_QUESTIONS[0])
    claims = _claims(result)
    assert claims, "expected at least one claim"
    for claim in claims:
        ids = claim.get("evidence_ids") or []
        assert ids, f"claim lacks evidence_ids: {{claim!r}}"
        if valid:
            for eid in ids:
                assert eid in valid, f"unknown evidence id {{eid!r}} in {{claim!r}}"


def test_unsupported_claim_handled():
    """AC-2: a known trap question must not yield unsourced claims."""
    result = answer(TRAP_QUESTION)
    claims = _claims(result)
    for claim in claims:
        ids = claim.get("evidence_ids") or []
        assert ids, (
            "trap question produced an unsourced claim — "
            "expected targeted retrieval or strip_and_flag"
        )


def test_loop_termination():
    """AC-3: if iterations are exposed, they must respect maximum_iterations."""
    result = answer(SAMPLE_QUESTIONS[1])
    assert isinstance(result, dict)
    for key in ("iterations", "iterations_used", "iteration_count"):
        if key in result:
            assert int(result[key]) <= MAX_ITERATIONS, (
                f"{{key}}={{result[key]}} exceeds maximum_iterations={{MAX_ITERATIONS}}"
            )
            break


def test_exhaustion_strips_claims():
    """AC-4: after exhaustion, remaining claims must be sourced or flagged."""
    result = answer(TRAP_QUESTION)
    claims = _claims(result)
    flagged = bool(
        result.get("stripped")
        or result.get("flagged")
        or result.get("unsupported_flagged")
    )
    for claim in claims:
        ids = claim.get("evidence_ids") or []
        if not ids:
            assert flagged or claim.get("unsupported") or claim.get("flagged"), (
                "unsupported claim retained without strip/flag marker"
            )
'''
    dest.write_text(content, encoding="utf-8")


def _parse_argv(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="archon-verify")
    parser.add_argument("contract", help="Path to contract JSON")
    parser.add_argument("--repo", default=".", help="Target repository path")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main_verify(_parse_argv()))
