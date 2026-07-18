"""Smoke tests for archon.verify against the demo research-agent."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

from archon.verify import run_verify

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_CONTRACT = ROOT / "tests" / "fixtures" / "sample_contract.json"
DEMO = ROOT / "demo" / "research-agent"
AGENT = DEMO / "src" / "research_agent.py"
SCHEMA = json.loads((ROOT / "contracts" / "contract.schema.json").read_text(encoding="utf-8"))
APPLY_FIX = ROOT / "scripts" / "apply_reference_fix.sh"


def _force_broken_agent() -> None:
    """Restore the shared demo broken baseline (best-effort; races possible)."""
    assert APPLY_FIX.is_file()
    subprocess.run(
        [str(APPLY_FIX), "--revert"],
        cwd=str(ROOT),
        check=False,
        capture_output=True,
        text=True,
    )
    bak = DEMO / "src" / "research_agent.py.broken.bak"
    if bak.is_file():
        bak.unlink()
    for pycache in DEMO.rglob("__pycache__"):
        if pycache.is_dir():
            shutil.rmtree(pycache, ignore_errors=True)


def _isolated_demo(tmp_path: Path, *, fixed: bool) -> Path:
    """Copy demo tree so concurrent agents cannot flip research_agent.py mid-test."""
    dest = tmp_path / "research-agent"
    shutil.copytree(
        DEMO,
        dest,
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            ".pytest_cache",
            "*.broken.bak",
            ".archon_agent.lock.d",
        ),
    )
    agent = dest / "src" / "research_agent.py"
    fixed_src = dest / "src" / "research_agent_fixed.py"
    # Always start from git's broken baseline content, then optionally apply fix
    # from the copy's own fixed file (no shared-path apply script).
    broken_text = subprocess.check_output(
        ["git", "show", "HEAD:demo/research-agent/src/research_agent.py"],
        cwd=str(ROOT),
        text=True,
    )
    # Commit broken baseline, then optionally leave the fix as a working-tree edit
    # so scope_diff sees src/research_agent.py within allowed_files.
    agent.write_text(broken_text, encoding="utf-8")
    subprocess.run(["git", "init"], cwd=str(dest), check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=str(dest), check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=archon@test",
            "-c",
            "user.name=archon",
            "commit",
            "-m",
            "baseline",
            "--quiet",
        ],
        cwd=str(dest),
        check=True,
        capture_output=True,
    )
    if fixed:
        agent.write_text(fixed_src.read_text(encoding="utf-8"), encoding="utf-8")
    return dest


@pytest.fixture(scope="module")
def contract_path() -> Path:
    assert FIXTURE_CONTRACT.is_file()
    data = json.loads(FIXTURE_CONTRACT.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=SCHEMA)
    return FIXTURE_CONTRACT


@pytest.fixture(autouse=True)
def _restore_shared_demo_after_test():
    yield
    _force_broken_agent()


def test_fixture_contract_validates(contract_path: Path):
    data = json.loads(contract_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=SCHEMA)
    assert data["stop"]["minimum_evidence_coverage"] == 0.95


def test_verify_red_on_broken_agent(contract_path: Path, tmp_path: Path):
    """Broken demo agent must fail verify with coverage around 0.5–0.7."""
    demo = _isolated_demo(tmp_path, fixed=False)
    agent = demo / "src" / "research_agent.py"
    text = agent.read_text(encoding="utf-8")
    assert "INVENTED" in text or "invent" in text.lower() or "unsupported" in text.lower()

    verdict = run_verify(contract_path, repo=demo)
    assert verdict["verdict"] == "fail"
    cov = float(verdict["measured_coverage"])
    assert 0.3 <= cov <= 0.75, f"expected ~0.5 coverage on broken agent, got {cov}"
    failed = [c for c in verdict["per_criterion"] if c["result"] == "fail"]
    assert failed, "expected at least one failing acceptance criterion"


def test_verify_green_after_reference_fix(contract_path: Path, tmp_path: Path):
    """After applying the reference fix into an isolated tree, verify passes."""
    demo = _isolated_demo(tmp_path, fixed=True)
    assert "FIXED offline research agent" in (demo / "src" / "research_agent.py").read_text(
        encoding="utf-8"
    )

    verdict = run_verify(contract_path, repo=demo)
    assert verdict["verdict"] == "pass", json.dumps(verdict, indent=2)
    assert float(verdict["measured_coverage"]) >= 0.95
    assert all(c["result"] == "pass" for c in verdict["per_criterion"])
    assert verdict["scope_check"]["result"] == "pass"


def test_cli_verify_exit_codes(contract_path: Path, tmp_path: Path):
    """archon verify exits 1 on broken, 0 on fixed (isolated trees)."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + (
        (os.pathsep + env["PYTHONPATH"]) if env.get("PYTHONPATH") else ""
    )

    red_demo = _isolated_demo(tmp_path / "red", fixed=False)
    cli_red = [
        sys.executable,
        "-m",
        "archon.cli",
        "verify",
        str(contract_path),
        "--repo",
        str(red_demo),
    ]
    red = subprocess.run(cli_red, cwd=str(ROOT), capture_output=True, text=True, env=env)
    assert red.returncode == 1, red.stdout + red.stderr
    red_payload = json.loads(red.stdout)
    assert red_payload["verdict"] == "fail"
    assert 0.3 <= float(red_payload["measured_coverage"]) <= 0.75

    green_demo = _isolated_demo(tmp_path / "green", fixed=True)
    cli_green = [
        sys.executable,
        "-m",
        "archon.cli",
        "verify",
        str(contract_path),
        "--repo",
        str(green_demo),
    ]
    green = subprocess.run(cli_green, cwd=str(ROOT), capture_output=True, text=True, env=env)
    assert green.returncode == 0, green.stdout + green.stderr
    green_payload = json.loads(green.stdout)
    assert green_payload["verdict"] == "pass"
    assert float(green_payload["measured_coverage"]) >= 0.95


def test_copy_fixture_into_tmp_repo(contract_path: Path, tmp_path: Path):
    """Unit-style smoke: verify against a copied demo tree (no git → scope fail)."""
    dest = tmp_path / "research-agent"
    shutil.copytree(
        DEMO,
        dest,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )
    # Without git, scope_diff fails → overall fail, but coverage still measured.
    verdict = run_verify(contract_path, repo=dest)
    assert "measured_coverage" in verdict
    assert isinstance(verdict["per_criterion"], list)
    assert verdict["scope_check"]["result"] == "fail"
