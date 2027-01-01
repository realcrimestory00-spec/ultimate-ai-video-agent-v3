
"""
Ultimate AI Video Agent V3
Shared Google Gen AI SDK client supporting Gemini Developer API and Vertex AI.
"""

from __future__ import annotations

import inspect
import logging
from typing import Optional

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from tenacity import (
    AsyncRetrying,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from config import Settings, settings

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504, 529}
_shared_client: Optional["GeminiClient"] = None


def _is_retryable_error(exc: BaseException) -> bool:
    """Return True for transient network errors or retryable API errors."""
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)):
        return True

    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        return code in _RETRYABLE_STATUS_CODES

    exc_module = type(exc).__module__
    exc_name = type(exc).__name__

    if exc_module.startswith("httpx") and exc_name in {
        "TimeoutException",
        "ConnectTimeout",
        "ReadTimeout",
        "WriteTimeout",
        "PoolTimeout",
        "ConnectError",
        "NetworkError",
        "RemoteProtocolError",
    }:
        return True

    return False


def _vertex_client_kwargs(
    project: str,
    location: str,
    http_options: types.HttpOptions | None = None,
) -> dict:
    """Build Vertex AI client kwargs compatible with the installed SDK."""

    params = inspect.signature(genai.Client.__init__).parameters

    kwargs: dict = {
        "project": project,
        "location": location,
    }

    if "enterprise" in params:
        kwargs["enterprise"] = True
    elif "vertexai" in params:
        kwargs["vertexai"] = True
    else:
        raise RuntimeError(
            "Installed google-genai SDK does not expose "
            "'enterprise' or 'vertexai' parameters."
        )

    if http_options is not None:
        kwargs["http_options"] = http_options

    return kwargs


def build_genai_client(
    app_settings: Settings = settings,
    backend: str | None = None,
    location: str | None = None,
    api_version: str | None = None,
) -> genai.Client:
    """Construct a Google Gen AI client for a selected backend."""

    selected_backend = (
        backend or app_settings.GOOGLE_API_BACKEND or ""
    ).strip().lower()

    effective_version = (api_version or "").strip()

    http_options = (
        types.HttpOptions(api_version=effective_version)
        if effective_version
        else None
    )

    if selected_backend == "developer":
        api_key = (app_settings.GOOGLE_API_KEY or "").strip()

        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY is missing. Set GOOGLE_API_KEY "
                "in your private .env file or configure Vertex AI."
            )

        kwargs: dict = {"api_key": api_key}

        if http_options is not None:
            kwargs["http_options"] = http_options

        return genai.Client(**kwargs)

    if selected_backend == "vertex":
        project = (app_settings.GOOGLE_CLOUD_PROJECT or "").strip()

        selected_location = (
            location or app_settings.GOOGLE_CLOUD_LOCATION or ""
        ).strip()

        if not project or not selected_location:
            raise ValueError(
                "GOOGLE_CLOUD_PROJECT and a valid location are required "
                "when using the Vertex AI backend."
            )

        return genai.Client(
            **_vertex_client_kwargs(
                project=project,
                location=selected_location,
                http_options=http_options,
            )
        )

    raise ValueError(
        f"Unsupported Google AI backend '{selected_backend}'. "
        "Expected 'developer' or 'vertex'."
    )


class GeminiClient:
    """Handles communication with Gemini through the Google Gen AI SDK."""

    def __init__(
        self,
        app_settings: Settings = settings,
        backend: str | None = None,
        location: str | None = None,
        api_version: str | None = None,
    ):
        self.settings = app_settings
        self.backend = (
            backend or app_settings.GOOGLE_API_BACKEND
        ).strip().lower()

        self.client = build_genai_client(
            app_settings=app_settings,
            backend=self.backend,
            location=location,
            api_version=api_version,
        )

        self.model = app_settings.GOOGLE_MODEL

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.7,
        response_mime_type: str | None = None,
        model: str | None = None,
    ) -> str:
        """Generate text with transient retries."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        config_kwargs: dict = {
            "temperature": temperature,
            "system_instruction": system_instruction,
        }

        if response_mime_type:
            config_kwargs["response_mime_type"] = response_mime_type

        config = types.GenerateContentConfig(**config_kwargs)
        target_model = model or self.model

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(
                max(1, self.settings.API_MAX_RETRIES)
            ),
            wait=wait_exponential(
                multiplier=1,
                min=self.settings.API_RETRY_MIN_SECONDS,
                max=self.settings.API_RETRY_MAX_SECONDS,
            ),
            retry=retry_if_exception(_is_retryable_error),
            reraise=True,
        ):
            with attempt:
                response = await self.client.aio.models.generate_content(
                    model=target_model,
                    contents=prompt,
                    config=config,
                )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return response.text

    def list_available_models(self) -> list[str]:
        """List model identifiers visible to the configured backend."""

        return [
            getattr(model, "name", str(model))
            for model in self.client.models.list()
        ]


def get_gemini_client() -> GeminiClient:
    """Return a shared GeminiClient for the default backend."""

    global _shared_client

    if _shared_client is None:
        _shared_client = GeminiClient()

    return _shared_client


def reset_gemini_client() -> None:
    """Clear the cached client instance."""

    global _shared_client
    _shared_client = None
    
