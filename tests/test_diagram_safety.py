"""Tests for the diagram safety checks. No Gemini call is made: parse_diagram_reply is plain Python."""
import json

from backend.agents.diagram_agent import parse_diagram_reply


def _reply(code: str) -> str:
    return json.dumps({"diagrams": [{"kind": "architecture", "title": "Test", "mermaid": code}]})


def test_plain_flowchart_is_kept_and_labelled_inferred():
    diagrams, problems = parse_diagram_reply(_reply("flowchart LR\n  A[Web app] --> B[API]"))
    assert len(diagrams) == 1
    assert problems == []
    assert diagrams[0]["label"] == "inferred"


def test_html_tag_is_dropped():
    diagrams, problems = parse_diagram_reply(_reply("flowchart LR\n  A[<b>Web</b>] --> B[API]"))
    assert diagrams == []
    assert any("HTML" in problem for problem in problems)


def test_click_line_is_dropped():
    code = 'flowchart LR\n  A[Web] --> B[API]\n  click A "https://example.com"'
    diagrams, problems = parse_diagram_reply(_reply(code))
    assert diagrams == []
    assert len(problems) == 1


def test_word_click_inside_a_label_is_kept():
    diagrams, _ = parse_diagram_reply(_reply("flowchart LR\n  A[Click the button] --> B[API]"))
    assert len(diagrams) == 1


def test_directive_block_is_dropped():
    code = "flowchart LR\n  %%{init: {'theme': 'base'}}%%\n  A --> B"
    diagrams, problems = parse_diagram_reply(_reply(code))
    assert diagrams == []
    assert any("directive" in problem for problem in problems)