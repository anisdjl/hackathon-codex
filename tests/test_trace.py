from pathlib import Path

from archon.trace import stream_trace


def test_trace_streams_real_contract_events(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "agent.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "test_agent.py").write_text("", encoding="utf-8")

    events = list(
        stream_trace(
            "My research agent makes up citations.",
            repo=tmp_path,
            output_json=tmp_path / ".archon" / "contract.json",
            output_md=tmp_path / ".archon" / "prompt.md",
            verify=False,
        )
    )

    assert [event["type"] for event in events] == [
        "run_started",
        "diagnosis_complete",
        "recommendation_complete",
        "contract_built",
        "artifacts_written",
        "run_complete",
    ]
    assert events[2]["pattern"] == "loop"
    assert events[3]["workflow"]["nodes"][0] == "request"
    assert (tmp_path / ".archon" / "contract.json").is_file()
    assert (tmp_path / ".archon" / "prompt.md").is_file()
