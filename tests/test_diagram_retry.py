"""Tests for the one retry when Gemini returns invalid JSON for diagrams. No network calls are made."""
import json
from types import SimpleNamespace

import pytest

from backend.agents import diagram_agent

GOOD_REPLY = json.dumps({"diagrams": [{"kind": "architecture", "title": "Test", "mermaid": "flowchart LR\n  A --> B"}]})


def _use_fake_gemini(monkeypatch, replies):
    """Replaces the Gemini client. Each call takes the next reply from the list. Returns the list of calls."""
    calls = []

    class FakeModels:
        def generate_content(self, model, contents):
            calls.append(model)
            return SimpleNamespace(text=replies.pop(0))

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    monkeypatch.setattr(diagram_agent.genai, "Client", FakeClient)
    monkeypatch.setattr(
        diagram_agent,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="test-model"),
    )
    return calls


def test_valid_first_reply_makes_one_call(monkeypatch):
    calls = _use_fake_gemini(monkeypatch, [GOOD_REPLY])
    diagrams, problems = diagram_agent.build_diagrams("analysis text")
    assert len(calls) == 1
    assert len(diagrams) == 1
    assert problems == []


def test_invalid_then_valid_reply_retries_once(monkeypatch):
    calls = _use_fake_gemini(monkeypatch, ["not json at all", GOOD_REPLY])
    diagrams, _ = diagram_agent.build_diagrams("analysis text")
    assert len(calls) == 2
    assert len(diagrams) == 1


def test_two_invalid_replies_stop_after_two_calls(monkeypatch):
    calls = _use_fake_gemini(monkeypatch, ["bad one", "bad two"])
    diagrams, problems = diagram_agent.build_diagrams("analysis text")
    assert len(calls) == 2
    assert diagrams == []
    assert any("not valid JSON" in problem for problem in problems)


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.setattr(
        diagram_agent,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="", gemini_model="test-model"),
    )
    with pytest.raises(RuntimeError):
        diagram_agent.build_diagrams("analysis text")