
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from backend.main import app
from backend.api import routes
from backend.schemas.analysis import AnalysisResponse


client = TestClient(app, raise_server_exceptions=False)


def create_test_png():
    """Create a small, valid PNG image in memory."""
    buffer = BytesIO()
    Image.new("RGB", (32, 32), color="blue").save(
        buffer, format="PNG"
    )
    return buffer.getvalue()


def test_upload_screenshot_then_submit_evidence_for_analysis(
    monkeypatch, tmp_path
):
    # Keep all uploaded test files inside pytest's temporary directory.
    from backend.services import evidence_intake_service

    temporary_project_root = tmp_path
    temporary_upload_directory = (
        temporary_project_root / "storage" / "uploads"
    )

    monkeypatch.setattr(
        evidence_intake_service,
        "PROJECT_ROOT",
        temporary_project_root,
    )
    monkeypatch.setattr(
        evidence_intake_service,
        "UPLOAD_DIRECTORY",
        temporary_upload_directory,
    )

    captured_requests = []

    def fake_analyze_application(request):
        captured_requests.append(request)

        return AnalysisResponse(
            app_name=request.app_name,
            summary="A task management app with a visual screen.",
            features=["View task screen"],
            status="completed",
            note="Mock end-to-end analysis.",
        )

    monkeypatch.setattr(
        routes,
        "analyze_application",
        fake_analyze_application,
    )

    # Step 1: Upload the application description and screenshot.
    upload_response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Task Manager",
            "description": (
                "An application that lets users create "
                "and manage their daily tasks."
            ),
        },
        files=[
            (
                "screenshots",
                ("screen.png", create_test_png(), "image/png"),
            )
        ],
    )

    assert upload_response.status_code == 200, upload_response.text

    upload_data = upload_response.json()

    # One description record plus one screenshot record.
    assert upload_data["evidence_count"] == 2

    screenshot_evidence = next(
        item
        for item in upload_data["evidence"]
        if item["source_type"] == "screenshot"
    )

    # Confirm that the screenshot was actually stored.
    screenshot_path = (
        temporary_project_root
        / screenshot_evidence["source_reference"]
    )
    assert screenshot_path.is_file()

    # Step 2: Submit the returned evidence to the analysis endpoint.
    analysis_response = client.post(
        "/api/v1/analyses",
        json={
            "app_name": upload_data["app_name"],
            "description": upload_data["description"],
            "evidence": upload_data["evidence"],
        },
    )

    assert analysis_response.status_code == 200, analysis_response.text

    analysis_data = analysis_response.json()
    assert analysis_data["status"] == "completed"
    assert analysis_data["app_name"] == "Task Manager"

    # Step 3: Confirm that analysis received the uploaded screenshot reference.
    assert len(captured_requests) == 1

    received_evidence = captured_requests[0].evidence

    assert any(
        item.evidence_id == screenshot_evidence["evidence_id"]
        and item.source_reference
        == screenshot_evidence["source_reference"]
        for item in received_evidence
    )
