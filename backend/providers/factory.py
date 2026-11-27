
from backend.config import get_settings
from backend.providers.base import AIProviderError
from backend.providers.gemini_provider import GeminiProvider


def get_ai_provider():
    """Return the configured AI provider."""

    settings = get_settings()
    provider_name = settings.ai_provider.strip().lower()

    if provider_name == "gemini":
        return GeminiProvider()

    if provider_name == "ollama":
        raise AIProviderError(
            "Ollama provider is not implemented yet. "
            "Select AI_PROVIDER=gemini in the .env file."
        )

    raise AIProviderError(
        f"Unsupported AI provider: {provider_name}"
    )
