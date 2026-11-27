
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.main import app
from backend.services import evidence_intake_service


client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def temporary_upload_directory(tmp_path, monkeypatch):
    project_root = tmp_path
    upload_directory = project_root / "storage" / "uploads"

    monkeypatch.setattr(
        evidence_intake_service, "PROJECT_ROOT", project_root
    )
    monkeypatch.setattr(
        evidence_intake_service, "UPLOAD_DIRECTORY", upload_directory
    )

    return upload_directory


def make_png_bytes():
    buffer = BytesIO()
    image = Image.new("RGB", (20, 20), color="blue")
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_description_without_screenshots_is_accepted(
    temporary_upload_directory,
):
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["evidence_count"] == 1
    assert body["evidence"][0]["source_type"] == "description"
    assert not temporary_upload_directory.exists()


def test_valid_screenshot_is_stored_and_registered(
    temporary_upload_directory,
):
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                ("screen.png", make_png_bytes(), "image/png"),
            )
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["evidence_count"] == 2

    screenshot = body["evidence"][1]
    assert screenshot["source_type"] == "screenshot"
    assert screenshot["source_reference"].startswith(
        "storage/uploads/"
    )
    assert len(list(temporary_upload_directory.iterdir())) == 1


def test_multiple_screenshots_are_accepted(
    temporary_upload_directory,
):
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            ("screenshots", ("one.png", make_png_bytes(), "image/png")),
            ("screenshots", ("two.png", make_png_bytes(), "image/png")),
        ],
    )

    assert response.status_code == 200
    assert response.json()["evidence_count"] == 3
    assert len(list(temporary_upload_directory.iterdir())) == 2


def test_non_image_file_is_rejected(temporary_upload_directory):
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                ("fake.png", b"this is not an image", "image/png"),
            )
        ],
    )

    assert response.status_code == 400
    assert not temporary_upload_directory.exists()


def test_oversized_screenshot_is_rejected(
    temporary_upload_directory, monkeypatch
):
    monkeypatch.setattr(
        evidence_intake_service, "MAX_FILE_SIZE", 10
    )

    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                ("large.png", make_png_bytes(), "image/png"),
            )
        ],
    )

    assert response.status_code == 413
    assert not temporary_upload_directory.exists()


def test_missing_description_is_rejected():
    response = client.post(
        "/api/v1/evidence",
        data={"app_name": "Food Delivery App"},
    )

    assert response.status_code == 422


def test_blank_description_is_rejected():
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": "   ",
        },
    )

    assert response.status_code == 422

def test_generated_screenshot_filename_is_safe(
    temporary_upload_directory,
):
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                ("../../unsafe.png", make_png_bytes(), "image/png"),
            )
        ],
    )

    assert response.status_code == 200

    stored_files = list(temporary_upload_directory.iterdir())
    assert len(stored_files) == 1
    assert stored_files[0].parent == temporary_upload_directory
    assert stored_files[0].suffix == ".png"
    assert stored_files[0].name != "unsafe.png"



def test_more_than_ten_screenshots_are_rejected(
    temporary_upload_directory,
):
    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                (f"screen_{i}.png", make_png_bytes(), "image/png"),
            )
            for i in range(11)
        ],
    )

    assert response.status_code == 400
    assert "maximum of 10" in response.json()["detail"]
    assert not temporary_upload_directory.exists()


def test_unsupported_image_format_is_rejected(
    temporary_upload_directory,
):
    buffer = BytesIO()
    Image.new("RGB", (20, 20), color="red").save(
        buffer, format="BMP"
    )

    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                ("screen.bmp", buffer.getvalue(), "image/bmp"),
            )
        ],
    )

    assert response.status_code == 400
    assert "Only PNG, JPEG, and WebP" in response.json()["detail"]
    assert not temporary_upload_directory.exists()


def test_image_exceeding_pixel_limit_is_rejected(
    temporary_upload_directory, monkeypatch
):
    monkeypatch.setattr(
        evidence_intake_service, "MAX_IMAGE_PIXELS", 100
    )

    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            (
                "screenshots",
                ("screen.png", make_png_bytes(), "image/png"),
            )
        ],
    )

    assert response.status_code == 400
    assert "dimensions exceed" in response.json()["detail"]
    assert not temporary_upload_directory.exists()


def test_storage_failure_cleans_up_partial_files(
    temporary_upload_directory, monkeypatch
):
    original_open = Path.open
    attempted_destinations = []

    def failing_open(path, *args, **kwargs):
        if path.parent == temporary_upload_directory:
            attempted_destinations.append(path)

            if len(attempted_destinations) == 2:
                raise OSError("Simulated disk write failure")

        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)

    response = client.post(
        "/api/v1/evidence",
        data={
            "app_name": "Food Delivery App",
            "description": (
                "Users can browse restaurants and order food online."
            ),
        },
        files=[
            ("screenshots", ("one.png", make_png_bytes(), "image/png")),
            ("screenshots", ("two.png", make_png_bytes(), "image/png")),
        ],
    )

    assert response.status_code == 500
    assert list(temporary_upload_directory.iterdir()) == []

