from pathlib import Path

import pytest

from backend.providers.base import AIProviderError
from backend.schemas.analysis import AnalysisRequest
from backend.schemas.application import Evidence, EvidenceSourceType
from backend.services import analysis_service


class FakeAIProvider:
    def __init__(self):
        self.text_calls = []
        self.image_calls = []

    def get_response(self, evidence_id):
        return f"""
        {{
            "purpose": "A task management application",
            "technologies": [],
            "features": [
                {{
                    "feature_id": "feature_1",
                    "name": "Create tasks",
                    "description": "Users can create tasks.",
                    "claim_type": "observed",
                    "evidence_ids": ["{evidence_id}"],
                    "confidence": 0.95
                }}
            ],
            "components": [],
            "relationships": [],
            "uncertainties": []
        }}
        """

    def analyze_text(self, prompt):
        self.text_calls.append(prompt)
        return self.get_response("description-1")

    def analyze_images(self, prompt, image_paths):
        self.image_calls.append((prompt, image_paths))
        return self.get_response("ev_test_screenshot")


def make_request(evidence=None):
    return AnalysisRequest(
        app_name="Task Manager",
        description=(
            "An application that lets users create "
            "and manage their daily tasks."
        ),
        evidence=evidence or [],
    )


def make_screenshot_evidence(path):
    return Evidence(
        evidence_id="ev_test_screenshot",
        source_type=EvidenceSourceType.SCREENSHOT,
        description="Task Manager screenshot",
        source_reference=path,
    )


def test_screenshot_is_sent_to_image_provider(
    tmp_path, monkeypatch
):
    upload_dir = tmp_path / "storage" / "uploads"
    upload_dir.mkdir(parents=True)

    screenshot = upload_dir / "screen.png"
    screenshot.write_bytes(b"test image placeholder")

    monkeypatch.setattr(
        analysis_service, "PROJECT_ROOT", tmp_path
    )
    monkeypatch.setattr(
        analysis_service,
        "UPLOAD_DIRECTORY",
        upload_dir.resolve(),
    )

    provider = FakeAIProvider()

    monkeypatch.setattr(
        analysis_service, "get_ai_provider", lambda: provider
    )

    request = make_request([
        make_screenshot_evidence("storage/uploads/screen.png")
    ])

    result = analysis_service.analyze_application(request)

    assert result.status == "completed"
    assert result.application_model is not None
    assert len(provider.image_calls) == 1
    assert provider.text_calls == []
    assert provider.image_calls[0][1] == [screenshot.resolve()]


def test_missing_screenshot_is_rejected(
    tmp_path, monkeypatch
):
    upload_dir = tmp_path / "storage" / "uploads"
    upload_dir.mkdir(parents=True)

    monkeypatch.setattr(
        analysis_service, "PROJECT_ROOT", tmp_path
    )
    monkeypatch.setattr(
        analysis_service,
        "UPLOAD_DIRECTORY",
        upload_dir.resolve(),
    )

    provider = FakeAIProvider()

    monkeypatch.setattr(
        analysis_service, "get_ai_provider", lambda: provider
    )

    request = make_request([
        make_screenshot_evidence(
            "storage/uploads/missing.png"
        )
    ])

    with pytest.raises(
        AIProviderError,
        match="could not be found",
    ):
        analysis_service.analyze_application(request)

    assert provider.image_calls == []


def test_screenshot_path_outside_upload_directory_is_rejected(
    tmp_path, monkeypatch
):
    upload_dir = tmp_path / "storage" / "uploads"
    upload_dir.mkdir(parents=True)

    outside_file = tmp_path / "private.png"
    outside_file.write_bytes(b"test")

    monkeypatch.setattr(
        analysis_service, "PROJECT_ROOT", tmp_path
    )
    monkeypatch.setattr(
        analysis_service,
        "UPLOAD_DIRECTORY",
        upload_dir.resolve(),
    )

    provider = FakeAIProvider()

    monkeypatch.setattr(
        analysis_service, "get_ai_provider", lambda: provider
    )

    request = make_request([
        make_screenshot_evidence("private.png")
    ])

    with pytest.raises(
        AIProviderError,
        match="outside the upload directory",
    ):
        analysis_service.analyze_application(request)

    assert provider.image_calls == []


def test_text_only_request_uses_text_provider(monkeypatch):
    provider = FakeAIProvider()

    monkeypatch.setattr(
        analysis_service, "get_ai_provider", lambda: provider
    )

    result = analysis_service.analyze_application(make_request())

    assert result.status == "completed"
    assert result.application_model is not None
    assert len(provider.text_calls) == 1
    assert provider.image_calls == []


def test_screenshot_without_file_reference_is_rejected(
    monkeypatch
):
    provider = FakeAIProvider()

    monkeypatch.setattr(
        analysis_service, "get_ai_provider", lambda: provider
    )

    request = make_request([
        make_screenshot_evidence(None)
    ])

    with pytest.raises(
        AIProviderError,
        match="missing its file reference",
    ):
        analysis_service.analyze_application(request)

    assert provider.image_calls == []