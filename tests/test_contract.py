"""Smoke tests for archon.contract."""

import json
from pathlib import Path

import jsonschema

from archon.contract import build_contract, render_markdown, write_outputs


def test_contract_validates_schema(tmp_path: Path):
    contract = build_contract("makes up citations", repo=".")
    schema_path = Path(__file__).resolve().parents[1] / "contracts" / "contract.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    public = {k: v for k, v in contract.items() if not k.startswith("_")}
    jsonschema.validate(instance=public, schema=schema)
    assert public["architecture"]["pattern"] == "loop"

    out_json = tmp_path / "archon_contract.json"
    out_md = tmp_path / "codex_prompt.md"
    write_outputs(contract, str(out_json), str(out_md))
    assert out_json.is_file()
    md = out_md.read_text(encoding="utf-8")
    assert "## 1. Problem" in md
    assert "## 9. Implementation rules" in md
    assert "loop" in md


def test_render_has_sections():
    contract = build_contract("uses the wrong API")
    md = render_markdown(contract)
    for n in range(1, 10):
        assert f"## {n}." in md
