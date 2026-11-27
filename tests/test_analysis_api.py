from fastapi.testclient import TestClient

from backend.main import app
from backend.api import routes
from backend.providers.base import AIProviderError
from backend.schemas.analysis import AnalysisResponse

client = TestClient(app, raise_server_exceptions=False)


def test_create_analysis_success(monkeypatch):
    def fake_analyze_application(request):
        return AnalysisResponse(
            app_name=request.app_name,
            summary="A task management application.",
            features=["Create tasks", "View tasks"],
            status="completed",
            note="Mock analysis for testing.",
        )

    monkeypatch.setattr(
        routes,
        "analyze_application",
        fake_analyze_application,
    )

    response = client.post(
        "/api/v1/analyses",
        json={
            "app_name": "Task Manager",
            "description": (
                "An application that lets users create "
                "and manage their daily tasks."
            ),
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["app_name"] == "Task Manager"
    assert data["features"] == ["Create tasks", "View tasks"]
    assert data["status"] == "completed"


def test_create_analysis_provider_error(monkeypatch):
    def fake_analyze_application(request):
        raise AIProviderError("Sensitive provider details")

    monkeypatch.setattr(
        routes,
        "analyze_application",
        fake_analyze_application,
    )

    response = client.post(
        "/api/v1/analyses",
        json={
            "app_name": "Task Manager",
            "description": (
                "An application that lets users create "
                "and manage their daily tasks."
            ),
        },
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI analysis could not be completed. "
        "Check the AI provider configuration and try again."
    )
    assert "Sensitive provider details" not in response.text



def test_uploaded_evidence_can_be_sent_for_analysis(monkeypatch):
    captured_requests = []

    def fake_analyze_application(request):
        captured_requests.append(request)
        return AnalysisResponse(
            app_name=request.app_name,
            summary="An application analyzed using screenshot evidence.",
            features=["View task screen"],
            status="completed",
            note="Mock integration test.",
        )

    monkeypatch.setattr(
        routes,
        "analyze_application",
        fake_analyze_application,
    )

    evidence = {
        "evidence_id": "ev_test_screenshot",
        "source_type": "screenshot",
        "description": "Task Manager screenshot",
        "source_reference": "storage/uploads/test-screen.png",
    }

    response = client.post(
        "/api/v1/analyses",
        json={
            "app_name": "Task Manager",
            "description": (
                "An application that lets users create "
                "and manage their daily tasks."
            ),
            "evidence": [evidence],
        },
    )

    assert response.status_code == 200
    assert len(captured_requests) == 1
    assert len(captured_requests[0].evidence) == 1
    assert (
        captured_requests[0].evidence[0].source_reference
        == "storage/uploads/test-screen.png"
    )