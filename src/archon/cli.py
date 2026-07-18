"""Archon CLI — diagnose | recommend | contract | verify."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any


def _print_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def cmd_diagnose(args: argparse.Namespace) -> int:
    from archon.diagnose import diagnose

    result = diagnose(args.text, repo=args.repo)
    _print_json(result)
    return 0


def cmd_recommend(args: argparse.Namespace) -> int:
    from archon.recommend import recommend

    result = recommend(text=args.text, repo=args.repo)
    _print_json(result)
    return 0


def cmd_contract(args: argparse.Namespace) -> int:
    from archon.contract import build_contract, render_markdown, write_outputs

    contract = build_contract(text=args.text, repo=args.repo)
    json_path, md_path = write_outputs(
        contract,
        output_json=args.output,
        output_md=args.prompt_output,
    )
    print(render_markdown(contract), end="")
    print(f"\n<!-- archon_contract_path: {json_path} -->", file=sys.stderr)
    print(f"<!-- codex_prompt_path: {md_path} -->", file=sys.stderr)
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Delegate to verify.py when present; otherwise stub exit 2."""
    try:
        from archon.verify import main_verify
    except ImportError:
        del args
        _print_json(
            {
                "verdict": "fail",
                "detail": "archon verify is not implemented yet",
                "measured_coverage": 0.0,
                "per_criterion": [],
                "scope_check": "not_implemented",
            }
        )
        return 2
    return main_verify(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="archon",
        description="Architecture prompt engineer for Codex",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_diag = sub.add_parser("diagnose", help="Classify problem into failure modes")
    p_diag.add_argument("text", help="Free-text problem statement")
    p_diag.add_argument("--repo", default=".", help="Target repository path")
    p_diag.set_defaults(func=cmd_diagnose)

    p_rec = sub.add_parser("recommend", help="Select one of five architectures")
    p_rec.add_argument(
        "text",
        nargs="?",
        default=None,
        help="Problem statement (optional if cached from diagnose)",
    )
    p_rec.add_argument("--repo", default=".", help="Target repository path")
    p_rec.set_defaults(func=cmd_recommend)

    p_con = sub.add_parser("contract", help="Emit archon_contract.json + codex_prompt.md")
    p_con.add_argument(
        "text",
        nargs="?",
        default=None,
        help="Problem statement (optional if cached from diagnose)",
    )
    p_con.add_argument("--repo", default=".", help="Target repository path")
    p_con.add_argument(
        "--output",
        default="archon_contract.json",
        help="Output JSON path (default: archon_contract.json)",
    )
    p_con.add_argument(
        "--prompt-output",
        default="codex_prompt.md",
        help="Output markdown prompt path (default: codex_prompt.md)",
    )
    p_con.set_defaults(func=cmd_contract)

    p_ver = sub.add_parser("verify", help="Verify implementation against contract")
    p_ver.add_argument("contract", help="Path to archon_contract.json")
    p_ver.add_argument("--repo", default=".", help="Target repository path")
    p_ver.set_defaults(func=cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
