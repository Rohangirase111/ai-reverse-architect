"""Tests for diagram checking. None of these tests calls Gemini."""
import json

from backend.agents import diagram_agent


def test_valid_diagram_is_kept_and_labelled_inferred():
    reply = json.dumps({"diagrams": [
        {"kind": "architecture", "title": "System", "mermaid": "flowchart LR\n  A[Web app] --> B[API]"}
    ]})
    diagrams, problems = diagram_agent.parse_diagram_reply(reply)
    assert problems == []
    assert len(diagrams) == 1
    assert diagrams[0]["label"] == "inferred"
    assert diagrams[0]["mermaid"].startswith("flowchart LR")


def test_unknown_kind_and_unknown_mermaid_type_are_dropped():
    reply = json.dumps({"diagrams": [
        {"kind": "mind_map", "title": "x", "mermaid": "flowchart LR\n A --> B"},
        {"kind": "state", "title": "y", "mermaid": "pie title Pets\n \"Dogs\" : 3"},
    ]})
    diagrams, problems = diagram_agent.parse_diagram_reply(reply)
    assert diagrams == []
    assert len(problems) == 2


def test_code_fences_are_removed_from_the_reply_and_the_diagram():
    reply = "```json\n" + json.dumps({"diagrams": [
        {"kind": "sequence", "title": "Flow", "mermaid": "```mermaid\nsequenceDiagram\n  User->>API: request\n```"}
    ]}) + "\n```"
    diagrams, problems = diagram_agent.parse_diagram_reply(reply)
    assert problems == []
    assert diagrams[0]["mermaid"] == "sequenceDiagram\n  User->>API: request"


def test_non_json_reply_gives_no_diagrams_and_a_clear_note():
    diagrams, problems = diagram_agent.parse_diagram_reply("I cannot draw that.")
    assert diagrams == []
    assert "not valid JSON" in problems[0]