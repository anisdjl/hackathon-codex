from __future__ import annotations

import subprocess
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "codex-skills" / "archon-agent-architecture"


def _frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    _, raw, body = text.split("---", 2)
    assert "TODO" not in body
    return yaml.safe_load(raw)


def test_archon_codex_skill_metadata_and_instructions() -> None:
    metadata = _frontmatter(SKILL_DIR / "SKILL.md")

    assert metadata["name"] == "archon-agent-architecture"
    description = metadata["description"]
    assert "local Archon CLI" in description
    assert "/Users/oscar/Downloads/archon/.venv/bin/archon" in description

    body = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for command in ("diagnose", "recommend", "contract", "verify"):
        assert f"archon {command}" in body
    assert "which archon" in body
    assert "/opt/anaconda3/bin/archon" in body


def test_archon_tool_wrapper_uses_repo_local_cli() -> None:
    wrapper = SKILL_DIR / "scripts" / "archon-tool.sh"
    assert wrapper.exists()

    completed = subprocess.run(
        ["bash", str(wrapper), "--help"],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    assert "diagnose" in completed.stdout
    assert "recommend" in completed.stdout
