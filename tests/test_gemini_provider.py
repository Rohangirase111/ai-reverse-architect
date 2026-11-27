
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from backend.config import get_settings
from backend.providers.base import AIProviderError
from backend.providers.gemini_provider import GeminiProvider


@pytest.fixture(autouse=True)
def clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_missing_api_key_is_rejected():
    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings:
        mock_settings.return_value.gemini_api_key = "   "

        with pytest.raises(AIProviderError, match="API key is missing"):
            GeminiProvider()


def test_analyze_text_returns_model_response():
    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ) as mock_client_class:
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"

        client = mock_client_class.return_value
        client.models.generate_content.return_value.text = "  Analysis result  "

        provider = GeminiProvider()
        result = provider.analyze_text("Analyze this application")

        assert result == "Analysis result"
        client.models.generate_content.assert_called_once_with(
            model="test-model",
            contents="Analyze this application",
        )


def test_analyze_text_rejects_blank_prompt():
    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ):
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"

        provider = GeminiProvider()

        with pytest.raises(ValueError, match="Prompt must not be empty"):
            provider.analyze_text("   ")


def test_analyze_text_wraps_provider_failure():
    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ) as mock_client_class:
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"
        mock_client_class.return_value.models.generate_content.side_effect = (
            RuntimeError("simulated failure")
        )

        provider = GeminiProvider()

        with pytest.raises(
            AIProviderError, match="Gemini text analysis failed"
        ):
            provider.analyze_text("Analyze this application")


def test_analyze_images_sends_prompt_and_image(tmp_path: Path):
    image_path = tmp_path / "screen.png"
    image_path.write_bytes(b"fake-image-data")

    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ) as mock_client_class, patch(
        "backend.providers.gemini_provider.types.Part.from_bytes"
    ) as mock_part:
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"
        mock_part.return_value = MagicMock(name="image_part")

        client = mock_client_class.return_value
        client.models.generate_content.return_value.text = "Screen analysis"

        provider = GeminiProvider()
        result = provider.analyze_images(
            "Describe this screen",
            [image_path],
        )

        assert result == "Screen analysis"
        mock_part.assert_called_once_with(
            data=b"fake-image-data",
            mime_type="image/png",
        )
        client.models.generate_content.assert_called_once()


def test_analyze_images_rejects_unsupported_extension(tmp_path: Path):
    image_path = tmp_path / "screen.gif"
    image_path.write_bytes(b"image-data")

    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ):
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"

        provider = GeminiProvider()

        with pytest.raises(ValueError, match="Unsupported image extension"):
            provider.analyze_images("Describe this screen", [image_path])




def test_analyze_images_rejects_missing_file(tmp_path: Path):
    missing_image = tmp_path / "missing.png"

    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ):
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"

        provider = GeminiProvider()

        with pytest.raises(ValueError, match="does not exist"):
            provider.analyze_images("Analyze screenshot", [missing_image])


def test_analyze_images_rejects_empty_file(tmp_path: Path):
    empty_image = tmp_path / "empty.png"
    empty_image.write_bytes(b"")

    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ):
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"

        provider = GeminiProvider()

        with pytest.raises(ValueError, match="empty"):
            provider.analyze_images("Analyze screenshot", [empty_image])


def test_analyze_images_handles_read_failure(
    tmp_path: Path, monkeypatch
):
    image_path = tmp_path / "screen.png"
    image_path.write_bytes(b"placeholder")

    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ):
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"

        provider = GeminiProvider()

        def fail_read_bytes(self):
            raise OSError("simulated read failure")

        monkeypatch.setattr(Path, "read_bytes", fail_read_bytes)

        with pytest.raises(ValueError, match="Could not read"):
            provider.analyze_images("Analyze screenshot", [image_path])


def test_analyze_images_rejects_empty_model_response(
    tmp_path: Path,
):
    image_path = tmp_path / "screen.png"
    image_path.write_bytes(b"placeholder")

    with patch(
        "backend.providers.gemini_provider.get_settings"
    ) as mock_settings, patch(
        "backend.providers.gemini_provider.genai.Client"
    ) as mock_client_class, patch(
        "backend.providers.gemini_provider.types.Part.from_bytes"
    ) as mock_part:
        mock_settings.return_value.gemini_api_key = "test-key"
        mock_settings.return_value.gemini_model = "test-model"
        mock_part.return_value = MagicMock(name="image_part")

        client = mock_client_class.return_value
        client.models.generate_content.return_value.text = "  "

        provider = GeminiProvider()

        with pytest.raises(
            AIProviderError, match="empty image-analysis"
        ):
            provider.analyze_images("Analyze screenshot", [image_path])




