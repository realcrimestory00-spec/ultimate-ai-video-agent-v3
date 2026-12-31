
"""
Ultimate AI Video Agent V3
Google Gemini API client.
"""

from google import genai
from google.genai import types

from config import settings


class GeminiClient:
    """Handles communication with the Google Gemini API."""

    def __init__(self):
        if not settings.GOOGLE_API_KEY:
            raise ValueError(
                "GOOGLE_API_KEY is missing. "
                "Set it in your private .env file."
            )

        self.client = genai.Client(
            api_key=settings.GOOGLE_API_KEY
        )

        self.model = settings.GOOGLE_MODEL

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.7,
    ) -> str:
        """Generate text using the configured Gemini model."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
        )

        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return response.text


def get_gemini_client() -> GeminiClient:
    """Create a Gemini API client."""
    return GeminiClient()
  
