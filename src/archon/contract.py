"""Assemble, validate, write, and render architecture contracts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

from archon import __version__
from archon.recommend import recommend_full

_SCHEMA_CANDIDATES = (
    Path(__file__).resolve().parents[2] / "contracts" / "contract.schema.json",
    Path.cwd() / "contracts" / "contract.schema.json",
)

_DEFAULT_ALLOWED = [
    "src/*.py",
    "tests/*.py",
    "tests/archon/**",
]

_REPORT_FIELDS = [
    "contract_id",
    "changed_files",
    "verify_verdict",
    "measured_coverage",
    "iterations_used_in_tests",
    "residual_risks",
]


def _load_schema() -> dict[str, Any]:
    for path in _SCHEMA_CANDIDATES:
        if path.is_file():
            with path.open(encoding="utf-8") as fh:
                return json.load(fh)
    raise FileNotFoundError(
        "contracts/contract.schema.json not found; run from repo root"
    )


def _scan_allowed_files(repo: str | None) -> list[str]:
    """List existing src/*.py and tests/*.py under repo; else defaults."""
    if not repo:
        return list(_DEFAULT_ALLOWED)

    root = Path(repo)
    if not root.is_dir():
        return list(_DEFAULT_ALLOWED)

    found: list[str] = []
    for pattern in ("src/*.py", "tests/*.py"):
        for path in sorted(root.glob(pattern)):
            if path.is_file():
                found.append(str(path.relative_to(root)).replace("\\", "/"))

    if found:
        marker = "tests/archon/**"
        if marker not in found:
            found.append(marker)
        return found
    return list(_DEFAULT_ALLOWED)


def build_contract(text: str | None = None, repo: str | None = None) -> dict[str, Any]:
    """Assemble a schema-valid contract from diagnosis + architecture fiche."""
    arch = recommend_full(text, repo=repo)
    fiche = arch["_architecture"]
    diagnosis = arch["_diagnosis"]
    workflow = fiche["workflow"]

    contract: dict[str, Any] = {
        "contract_id": "arc-2026-0001",
        "generated_by": f"archon {__version__}",
        "problem": {
            "user_statement": arch["_problem_text"],
            "failure_modes": [
                {"id": m["id"], "confidence": m["confidence"]}
                for m in diagnosis["failure_modes"]
            ],
        },
        "architecture": {
            "pattern": arch["pattern"],
            "selection_trace": arch["selection_trace"],
            "rejected_alternatives": arch["rejected_alternatives"],
        },
        "scope": {
            "allowed_files": _scan_allowed_files(repo),
            "notes": "Modify only allowed_files; out-of-scope diffs fail verification.",
        },
        "workflow": {
            "nodes": list(workflow["nodes"]),
            "edges": [list(e) for e in workflow["edges"]],
        },
        "acceptance": list(fiche["default_acceptance"]),
        "stop": dict(fiche["default_stop"]),
        "report_shape": {"required_fields": list(_REPORT_FIELDS)},
    }
    if workflow.get("mermaid"):
        contract["workflow"]["mermaid"] = workflow["mermaid"].rstrip() + "\n"

    # Stash skeleton for markdown render (not part of frozen schema).
    contract["_prompt_skeleton"] = (fiche.get("prompt_skeleton") or "").strip()

    schema = _load_schema()
    public = {k: v for k, v in contract.items() if not k.startswith("_")}
    jsonschema.validate(instance=public, schema=schema)
    return contract


def write_outputs(
    contract: dict[str, Any],
    output_json: str = "archon_contract.json",
    output_md: str = "codex_prompt.md",
) -> tuple[str, str]:
    """Validate, write JSON + markdown, return absolute paths."""
    schema = _load_schema()
    public = {k: v for k, v in contract.items() if not k.startswith("_")}
    jsonschema.validate(instance=public, schema=schema)

    json_path = Path(output_json)
    json_path.write_text(
        json.dumps(public, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path = Path(output_md)
    md_path.write_text(render_markdown(contract), encoding="utf-8")
    return str(json_path.resolve()), str(md_path.resolve())


def render_markdown(contract: dict[str, Any]) -> str:
    """Render markdown in the style of ARCHITECTURE_CONTRACT_V2.md (sections 1–9)."""
    problem = contract["problem"]
    arch = contract["architecture"]
    scope = contract["scope"]
    workflow = contract["workflow"]
    acceptance = contract["acceptance"]
    stop = contract["stop"]
    report = contract["report_shape"]
    skeleton = (contract.get("_prompt_skeleton") or "").strip()

    modes = ", ".join(
        f"`{m['id']}` (confidence {m['confidence']})"
        for m in problem["failure_modes"]
    )

    trace_lines = "\n".join(f"  - {t}" for t in arch["selection_trace"])
    rejected = arch.get("rejected_alternatives") or []
    if rejected:
        rejected_lines = "\n".join(
            f"  - `{r['pattern']}` — rejected: {r['reason']}" for r in rejected
        )
    else:
        rejected_lines = "  - _(none)_"

    allowed_yaml = "\n".join(f"  - {f}" for f in scope["allowed_files"])

    mermaid = (workflow.get("mermaid") or "").rstrip()
    if not mermaid:
        lines = ["flowchart TD"]
        for a, b in workflow["edges"]:
            lines.append(f"    {a} --> {b}")
        mermaid = "\n".join(lines)

    nodes = workflow["nodes"]
    edges_yaml = "\n".join(f"  - [{e[0]}, {e[1]}]" for e in workflow["edges"])

    ac_rows = []
    for ac in acceptance:
        check = ac["check"]
        target = check.get("target", "")
        type_ = check["type"]
        if type_ == "pytest":
            cell = f"`pytest::{target.split('::')[-1] if '::' in target else target}`"
        elif type_ == "existing_suite":
            cell = "existing test suite still green"
        elif type_ == "scope_diff":
            cell = "`git diff` scope check (automatic)"
        else:
            cell = f"`{type_}:{target}`"
        ac_rows.append(f"| {ac['id']} | {ac['description']} | {cell} |")

    stop_json = json.dumps(stop, indent=2)
    report_example = {
        "contract_id": contract["contract_id"],
        "changed_files": ["..."],
        "verify_verdict": "pass",
        "measured_coverage": 0.0,
        "iterations_used_in_tests": 0,
        "residual_risks": ["..."],
    }
    for field in report.get("required_fields", []):
        report_example.setdefault(field, "...")

    notes = scope.get("notes") or ""
    cid = contract["contract_id"]
    gen = contract.get("generated_by", f"archon {__version__}")

    impl_rules = skeleton or (
        "Modify only `allowed_files`.\n"
        "- Preserve public signatures used outside the changed path.\n"
        "- No new dependencies without listing them in `residual_risks`.\n"
        "- Stop as soon as `archon verify` passes — additional refactoring is out of contract."
    )

    return f"""# Architecture Contract — `{arch["pattern"]}` (rendered)

> Generated by Archon. JSON is the source of truth; this markdown is the rendering
> injected into Codex's context. Codex must treat every section as binding.

```yaml
contract_id: {cid}
generated_by: {gen}
schema: contracts/contract.schema.json
```

You are implementing an Archon architecture contract. Do not start a broad redesign. Make the smallest change that satisfies every binding section below, then run the verification command and iterate until it passes.

## 1. Problem (normalized)

- **User statement:** "{problem["user_statement"]}"
- **Diagnosed failure modes:** {modes}.

## 2. Architecture decision

- **Pattern:** `{arch["pattern"]}`
- **Selection trace (rules that fired):**
{trace_lines}
- **Rejected alternatives:**
{rejected_lines}

## 3. Scope (binding)

```yaml
allowed_files:
{allowed_yaml}
forbidden:
  - "**"                     # everything else — any out-of-scope diff fails verification
```

{f"_Notes:_ {notes}" if notes else ""}

## 4. Required workflow (binding control flow)

```mermaid
{mermaid}
```

```yaml
# machine form — verify checks these edges exist in the implementation
nodes: {json.dumps(nodes)}
edges:
{edges_yaml}
```

## 5. Acceptance criteria (executable — prose is only commentary)

| ID | Check | Type |
|----|-------|------|
{chr(10).join(ac_rows)}

## 6. Stop conditions

```json
{stop_json}
```

## 7. Verification (run this, iterate until pass)

```bash
archon verify archon_contract.json --repo .
```

Verdict is JSON: overall `pass|fail`, per-criterion results, measured coverage, scope check. Do not report success while any criterion fails.

## 8. Completion report (required shape)

```json
{json.dumps(report_example, indent=2)}
```

## 9. Implementation rules

{impl_rules}
"""
