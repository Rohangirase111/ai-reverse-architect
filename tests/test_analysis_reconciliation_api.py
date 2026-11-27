
from fastapi.testclient import TestClient

from backend.main import app
from backend.services import analysis_service


client = TestClient(app)


class FakeProvider:
    def __init__(self, response):
        self.response = response

    def analyze_text(self, prompt):
        return self.response

    def analyze_images(self, prompt, image_paths):
        return self.response


def make_request():
    return {
        "app_name": "Travel Planner",
        "description": (
            "An application that helps users discover destinations "
            "and organize their travel itineraries."
        ),
    }


def test_api_returns_reconciliation_metrics(monkeypatch):

    provider = FakeProvider(
        """
        {
            "purpose": "A travel planning application",
            "claims": [
                {
                    "claim_id": "claim_1",
                    "subject": "User",
                    "predicate": "can access",
                    "value": "Dashboard",
                    "claim_type": "observed",
                    "evidence_ids": ["description-1"]
                },
                {
                    "claim_id": "claim_2",
                    "subject": "User",
                    "predicate": "can access",
                    "value": "Booking",
                    "claim_type": "inferred",
                    "evidence_ids": []
                }
            ]
        }
        """
    )

    monkeypatch.setattr(
        analysis_service,
        "get_ai_provider",
        lambda: provider,
    )

    response = client.post(
        "/api/v1/analyses",
        json=make_request(),
    )

    assert response.status_code == 200

    data = response.json()

    report = data["application_model"]["reconciliation"]

    assert report["total_claims"] == 2
    assert report["supported_claims"] == 1
    assert report["unsupported_claims"] == 1
    assert report["evidence_coverage"] == 50.0


def test_api_returns_zero_coverage_without_claims(monkeypatch):

    provider = FakeProvider(
        """
        {
            "purpose": "A travel planning application",
            "claims": [],
            "unresolved_questions": []
        }
        """
    )

    monkeypatch.setattr(
        analysis_service,
        "get_ai_provider",
        lambda: provider,
    )

    response = client.post(
        "/api/v1/analyses",
        json=make_request(),
    )

    assert response.status_code == 200

    report = response.json()[
        "application_model"
    ]["reconciliation"]

    assert report["total_claims"] == 0
    assert report["supported_claims"] == 0
    assert report["unsupported_claims"] == 0
    assert report["evidence_coverage"] == 0.0


def test_api_returns_claim_confidence_and_rationale(monkeypatch):

    provider = FakeProvider(
        """
        {
            "purpose": "A travel planning application",
            "claims": [
                {
                    "claim_id": "claim_1",
                    "subject": "User",
                    "predicate": "can access",
                    "value": "Dashboard",
                    "claim_type": "observed",
                    "evidence_ids": ["description-1"]
                }
            ]
        }
        """
    )

    monkeypatch.setattr(
        analysis_service,
        "get_ai_provider",
        lambda: provider,
    )

    response = client.post(
        "/api/v1/analyses",
        json=make_request(),
    )

    assert response.status_code == 200

    claim = response.json()[
        "application_model"
    ]["reconciliation"]["claims"][0]

    assert claim["confidence"] == 0.65
    assert claim["confidence_rationale"]
    assert "supporting evidence" in claim["confidence_rationale"]
