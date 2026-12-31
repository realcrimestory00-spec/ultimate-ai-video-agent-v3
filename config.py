
"""
Ultimate AI Video Agent V3
Gemini configuration and secure environment settings.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "Ultimate AI Video Agent V3"
    APP_VERSION: str = "3.0.0"
    DEBUG: bool = False

    # Google Gemini
    GOOGLE_API_KEY: str = ""
    GOOGLE_MODEL: str = "gemini-2.5-flash"

    # Google Veo (optional video generation configuration)
    GOOGLE_VIDEO_MODEL: str = "veo-3.1-generate-preview"

    # Video output
    OUTPUT_DIR: str = "outputs"
    TEMP_DIR: str = "temp"

    # Default video settings
    DEFAULT_RESOLUTION: str = "1080p"
    DEFAULT_FPS: int = 30
    DEFAULT_ASPECT_RATIO: str = "9:16"

    # API server
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()


settings = get_settings()
