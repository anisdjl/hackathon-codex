"""Smoke tests for archon.recommend — triple-decision proof."""

from archon.recommend import recommend


def test_triple_loop():
    result = recommend("makes up citations")
    assert result["pattern"] == "loop"
    assert len(result["rejected_alternatives"]) == 4


def test_triple_graph():
    result = recommend("uses the wrong API")
    assert result["pattern"] == "graph"


def test_triple_prompt():
    result = recommend("ignores my formatting instructions")
    assert result["pattern"] == "prompt"


def test_selection_trace_mentions_tiebreak():
    result = recommend("makes up citations")
    joined = " ".join(result["selection_trace"])
    assert "prompt < loop < graph < goal < mini-model" in joined
