"""Smoke tests for archon.diagnose."""

from archon.diagnose import diagnose


def test_makes_up_citations():
    result = diagnose("makes up citations")
    ids = {m["id"] for m in result["failure_modes"]}
    assert "unsupported-claims" in ids
    assert result["failure_modes"][0]["confidence"] >= 0.7


def test_wrong_api():
    result = diagnose("uses the wrong API")
    ids = {m["id"] for m in result["failure_modes"]}
    assert "tool-misrouting" in ids


def test_no_match_default():
    result = diagnose("zzzz totally unrelated xyz")
    assert result["failure_modes"][0]["id"] == "unsupported-claims"
    assert result["failure_modes"][0]["confidence"] == 0.4
    assert result.get("note") == "low-confidence default"


def test_context_loss():
    result = diagnose("agent forgets and loses track")
    ids = {m["id"] for m in result["failure_modes"]}
    assert "context-loss" in ids
