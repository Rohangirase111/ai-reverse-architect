import pytest

from backend.providers.base import AIProviderError
from backend.schemas.analysis import AnalysisRequest
from backend.services.analysis_service import analyze_application


class FakeProvider:
    def __init__(self, response: str):
        self.response = response
        self.received_prompt = ""

    def analyze_text(self, prompt: str) -> str:
        self.received_prompt = prompt
        return self.response

    def analyze_images(self, prompt, image_paths):
        self.received_prompt = prompt
        return self.response


def valid_ai_response():
    return """
    {
        "purpose": "A travel planning application",
        "technologies": [],
        "features": [
            {
                "feature_id": "feature_1",
                "name": "Search destinations",
                "description": "Users can search for travel destinations.",
                "claim_type": "observed",
                "evidence_ids": ["description-1"],
                "confidence": 0.95
            }
        ],
        "components": [],
        "relationships": [],
        "uncertainties": []
    }
    """


def make_request():
    return AnalysisRequest(
        app_name="Travel Planner",
        description=(
            "An application that helps users discover destinations "
            "and organize their travel itineraries."
        ),
    )


def test_analysis_service_returns_structured_result(monkeypatch):
    provider = FakeProvider(valid_ai_response())

    monkeypatch.setattr(
        "backend.services.analysis_service.get_ai_provider",
        lambda: provider,
    )

    result = analyze_application(make_request())

    assert result.app_name == "Travel Planner"
    assert result.summary == "A travel planning application"
    assert result.features == ["Search destinations"]
    assert result.status == "completed"

    assert result.application_model is not None
    assert result.application_model.app_name == "Travel Planner"
    assert len(result.application_model.features) == 1
    assert len(result.application_model.evidence) == 1

    assert (
        result.application_model.features[0].evidence_ids
        == ["description-1"]
    )

    assert "description-1" in provider.received_prompt


def test_analysis_service_rejects_invalid_json(monkeypatch):
    provider = FakeProvider("This is not JSON")

    monkeypatch.setattr(
        "backend.services.analysis_service.get_ai_provider",
        lambda: provider,
    )

    with pytest.raises(AIProviderError, match="invalid JSON"):
        analyze_application(make_request())


def test_analysis_service_rejects_unknown_evidence_id(monkeypatch):
    invalid_response = valid_ai_response().replace(
        "description-1",
        "unknown-evidence",
    )

    provider = FakeProvider(invalid_response)

    monkeypatch.setattr(
        "backend.services.analysis_service.get_ai_provider",
        lambda: provider,
    )

    with pytest.raises(
        AIProviderError,
        match="schema validation",
    ):
        analyze_application(make_request())


def test_analysis_service_rejects_invalid_claim_type(monkeypatch):
    invalid_response = valid_ai_response().replace(
        '"observed"',
        '"unsupported_claim"',
    )

    provider = FakeProvider(invalid_response)

    monkeypatch.setattr(
        "backend.services.analysis_service.get_ai_provider",
        lambda: provider,
    )

    with pytest.raises(
        AIProviderError,
        match="schema validation",
    ):
        analyze_application(make_request())