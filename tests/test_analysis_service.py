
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


def test_analysis_service_returns_structured_result(monkeypatch):
    provider = FakeProvider(
        '{"summary": "A travel planning app", '
        '"features": ["Search destinations", "Plan trips"]}'
    )

    monkeypatch.setattr(
        "backend.services.analysis_service.get_ai_provider",
        lambda: provider,
    )

    request = AnalysisRequest(
        app_name="Travel Planner",
        description=(
            "An application that helps users discover destinations "
            "and organize their travel itineraries."
        ),
    )

    result = analyze_application(request)

    assert result.app_name == "Travel Planner"
    assert result.summary == "A travel planning app"
    assert result.features == ["Search destinations", "Plan trips"]
    assert result.status == "completed"
    assert "Travel Planner" in provider.received_prompt


def test_analysis_service_rejects_invalid_json(monkeypatch):
    provider = FakeProvider("This is not JSON")

    monkeypatch.setattr(
        "backend.services.analysis_service.get_ai_provider",
        lambda: provider,
    )

    request = AnalysisRequest(
        app_name="Travel Planner",
        description=(
            "An application that helps users discover destinations "
            "and organize their travel itineraries."
        ),
    )

    with pytest.raises(AIProviderError, match="invalid JSON"):
        analyze_application(request)
