"""Offline tests for the schema retry in the Architecture Analyst. Gemini is replaced by a fake."""

import pytest
from pydantic import ValidationError

import backend.agents.architecture_agent as architecture_module
from backend.agents.common import AgentStepError
from backend.schemas.application import ComponentRelationship


class FakeResponse:
    def model_dump(self):
        return {
            "app_name": "Shop",
            "summary": "A summary.",
            "features": [],
            "status": "completed",
            "note": "",
            "application_model": None,
        }


def schema_error() -> RuntimeError:
    """Builds the same error shape the analysis service raises: a RuntimeError caused by a ValidationError."""
    try:
        ComponentRelationship()  # missing source_id, target_id, relationship_type
    except ValidationError as cause:
        try:
            raise RuntimeError("Analysis response failed schema validation.") from cause
        except RuntimeError as error:
            return error
    raise AssertionError("ComponentRelationship() should have failed validation")


def make_state() -> dict:
    return {
        "app_name": "Shop",
        "description": "A shop website that sells shoes online.",
        "website_url": "https://example.com",
        "repo_url": None,
        "attempts": 0,
        "trace": [],
        "website": {
            "status": "done",
            "source_url": "https://example.com",
            "evidence": [
                {
                    "evidence_id": "ev_website_1",
                    "source_type": "website",
                    "description": "Visible text: shoes",
                    "source_reference": "https://example.com",
                }
            ],
        },
        "repository": {"status": "skipped", "evidence": []},
    }


def install_fake(monkeypatch, replies: list) -> list:
    calls: list = []

    def fake(request):
        calls.append(request)
        reply = replies[len(calls) - 1]
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(architecture_module, "analyze_application", fake)
    return calls


def test_missing_fields_are_retried_once_and_then_succeed(monkeypatch):
    calls = install_fake(monkeypatch, [schema_error(), FakeResponse()])
    result = architecture_module.architecture_agent(make_state())

    assert len(calls) == 2
    assert "source_id" in calls[1].description  # the second request names the missing fields
    assert result["analysis"]["summary"] == "A summary."
    detail = result["trace"][0]["detail"]
    assert "asked once more" in detail
    assert "source_id" in detail


def test_repeated_missing_fields_are_reported_not_hidden(monkeypatch):
    calls = install_fake(monkeypatch, [schema_error(), schema_error()])
    with pytest.raises(AgentStepError, match="source_id"):
        architecture_module.architecture_agent(make_state())
    assert len(calls) == 2


def test_other_errors_are_not_retried(monkeypatch):
    calls = install_fake(monkeypatch, [RuntimeError("provider is down")])
    with pytest.raises(RuntimeError, match="provider is down"):
        architecture_module.architecture_agent(make_state())
    assert len(calls) == 1