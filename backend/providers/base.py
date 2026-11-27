
from abc import ABC, abstractmethod
from pathlib import Path


class AIProviderError(Exception):
    """Raised when an AI provider cannot complete a request."""


class AIProvider(ABC):
    """Common interface implemented by every AI provider."""

    @abstractmethod
    def analyze_text(self, prompt: str) -> str:
        """Analyze text and return the model's response."""
        raise NotImplementedError

    @abstractmethod
    def analyze_images(
        self,
        prompt: str,
        image_paths: list[Path],
    ) -> str:
        """Analyze images with a prompt and return the model's response."""
        raise NotImplementedError
