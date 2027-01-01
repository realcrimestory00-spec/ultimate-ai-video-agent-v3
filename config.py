"""
Ultimate AI Video Agent V3
Centralized Gemini Developer API, Vertex AI, and application configuration.
"""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded safely from environment variables or .env."""

    APP_NAME: str = "Ultimate AI Video Agent V3"
    APP_VERSION: str = "3.0.0"
    DEBUG: bool = False

    GOOGLE_API_BACKEND: Literal["developer", "vertex"] = "developer"

    GOOGLE_VIDEO_BACKEND: Literal["developer", "vertex"] = "vertex"
    GOOGLE_TTS_BACKEND: Literal["developer", "vertex"] | None = "vertex"
    GOOGLE_IMAGE_BACKEND: Literal["developer", "vertex"] | None = None

    GOOGLE_API_KEY: str = ""

    GOOGLE_CLOUD_PROJECT: str = ""
    GOOGLE_CLOUD_LOCATION: str = "us-central1"

    GOOGLE_TTS_LOCATION: str = "global"
    GOOGLE_VIDEO_LOCATION: str = "us-central1"
    GOOGLE_IMAGE_LOCATION: str = "global"

    GOOGLE_TTS_API_VERSION: str = ""
    GOOGLE_VIDEO_API_VERSION: str = ""
    GOOGLE_IMAGE_API_VERSION: str = ""

    GOOGLE_MODEL: str = "gemini-3.8-flash"
    GOOGLE_TTS_MODEL: str = "gemini-3.8-flash-tts"
    GOOGLE_VIDEO_MODEL: str = "veo-3.1-generate-001"
    GOOGLE_IMAGE_MODEL: str = "gemini-3.1-flash-lite-image"

    API_MAX_RETRIES: int = 3
    API_RETRY_MIN_SECONDS: float = 1.0
    API_RETRY_MAX_SECONDS: float = 10.0

    OUTPUT_DIR: str = "outputs"
    TEMP_DIR: str = "temp"

    DEFAULT_RESOLUTION: str = "1080p"
    DEFAULT_FPS: int = 30
    DEFAULT_ASPECT_RATIO: str = "9:16"

    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator(
        "GOOGLE_API_BACKEND",
        "GOOGLE_VIDEO_BACKEND",
        "GOOGLE_TTS_BACKEND",
        "GOOGLE_IMAGE_BACKEND",
        mode="before",
    )
    @classmethod
    def _normalize_backend(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            cleaned = value.strip().lower()
            return cleaned or None
        return value


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()


settings = get_settings()
