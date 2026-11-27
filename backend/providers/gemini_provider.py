
from pathlib import Path

from google import genai
from google.genai import types

from backend.config import get_settings
from backend.providers.base import AIProviderError


SUPPORTED_IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


class GeminiProvider:
    """Gemini implementation for text and screenshot analysis."""

    def __init__(self) -> None:
        settings = get_settings()

        if not settings.gemini_api_key.strip():
            raise AIProviderError(
                "Gemini API key is missing. Configure GEMINI_API_KEY "
                "in the project's .env file."
            )

        self.model = settings.gemini_model
        self.client = genai.Client(api_key=settings.gemini_api_key)

    def analyze_text(self, prompt: str) -> str:
        """Send a text prompt to Gemini."""

        if not prompt.strip():
            raise ValueError("Prompt must not be empty.")

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            result = response.text

            if not result or not result.strip():
                raise AIProviderError(
                    "Gemini returned an empty text response."
                )

            return result.strip()

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "Gemini text analysis failed. Check the API "
                "configuration, model availability, and connection."
            ) from exc

    def analyze_images(
        self,
        prompt: str,
        image_paths: list[Path],
    ) -> str:
        """Send a prompt and screenshots to Gemini."""

        if not prompt.strip():
            raise ValueError("Prompt must not be empty.")

        if not image_paths:
            raise ValueError("At least one image is required.")

        contents = [prompt]

        for image_path in image_paths:
            path = Path(image_path)
            mime_type = SUPPORTED_IMAGE_TYPES.get(
                path.suffix.lower()
            )

            if mime_type is None:
                raise ValueError(
                    f"Unsupported image extension: {path.suffix}"
                )

            if not path.is_file():
                raise ValueError(
                    f"Image file does not exist: {path.name}"
                )

            try:
                image_bytes = path.read_bytes()
            except OSError as exc:
                raise ValueError(
                    f"Could not read image file: {path.name}"
                ) from exc

            if not image_bytes:
                raise ValueError(
                    f"Image file is empty: {path.name}"
                )

            contents.append(
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=mime_type,
                )
            )

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
            )
            result = response.text

            if not result or not result.strip():
                raise AIProviderError(
                    "Gemini returned an empty image-analysis response."
                )

            return result.strip()

        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                "Gemini screenshot analysis failed. Check the "
                "API configuration, model availability, and connection."
            ) from exc
