
import pytest

from backend.schemas.analysis import AnalysisRequest
from backend.services import analysis_service
from backend.providers.base import AIProviderError


class FakeProvider:
    def __init__(self, response):
        self.response = response

    def analyze_text(self, prompt):
        return self.response

    def analyze_images(self, prompt, image_paths):
        return self.response


def make_request():
    return AnalysisRequest(
        app_name="Travel Planner",
        description=(
            "An application that helps users discover destinations "
            "and organize their travel itineraries."
        ),
    )


def test_analysis_includes_reconciliation_report(monkeypatch):
    provider = FakeProvider(
        """
        {
            "purpose": "A travel planning application",
            "claims": [
                {
                    "claim_id": "claim_1",
                    "subject": "User",
                    "predicate": "can access",
                    "value": "Destinations",
                    "claim_type": "observed",
                    "evidence_ids": ["description-1"]
                }
            ],
            "unresolved_questions": [
                {
                    "question_id": "question_1",
                    "question": "Does the application support booking?",
                    "related_claim_ids": ["claim_1"],
                    "reason": "Booking functionality is not established."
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

    result = analysis_service.analyze_application(
        make_request()
    )

    report = result.application_model.reconciliation

    assert report is not None
    assert len(report.claims) == 1
    assert report.claims[0].confidence == 0.65
    assert len(report.unresolved_questions) == 1


def test_analysis_detects_conflicting_claims(monkeypatch):
    provider = FakeProvider(
        """
        {
            "purpose": "A travel application",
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
                    "value": "Admin panel",
                    "claim_type": "inferred",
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

    result = analysis_service.analyze_application(
        make_request()
    )

    report = result.application_model.reconciliation

    assert len(report.contradictions) == 1
    assert report.contradictions[0].severity == "medium"


def test_analysis_rejects_unknown_claim_evidence(monkeypatch):
    provider = FakeProvider(
        """
        {
            "purpose": "A travel application",
            "claims": [
                {
                    "claim_id": "claim_1",
                    "subject": "User",
                    "predicate": "can access",
                    "value": "Dashboard",
                    "claim_type": "observed",
                    "evidence_ids": ["missing-evidence"]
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

    with pytest.raises(
        AIProviderError,
        match="Evidence reconciliation failed validation",
    ):
        analysis_service.analyze_application(
            make_request()
        )


def test_analysis_rejects_question_with_unknown_claim(monkeypatch):
    provider = FakeProvider(
        """
        {
            "purpose": "A travel application",
            "unresolved_questions": [
                {
                    "question_id": "question_1",
                    "question": "Is payment supported?",
                    "related_claim_ids": ["missing-claim"]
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

    with pytest.raises(
        AIProviderError,
        match="Evidence reconciliation failed validation",
    ):
        analysis_service.analyze_application(
            make_request()
        )


def test_analysis_ignores_ai_generated_confidence(monkeypatch):
    provider = FakeProvider(
        """
        {
            "purpose": "A travel application",
            "claims": [
                {
                    "claim_id": "claim_1",
                    "subject": "User",
                    "predicate": "can access",
                    "value": "Dashboard",
                    "claim_type": "observed",
                    "evidence_ids": ["description-1"],
                    "confidence": 0.01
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

    result = analysis_service.analyze_application(
        make_request()
    )

    claim = result.application_model.reconciliation.claims[0]

    assert claim.confidence == 0.65
    assert claim.confidence != 0.01
