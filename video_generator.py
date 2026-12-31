
"""
Ultimate AI Video Agent V3
Google Veo video generation integration.

Note:
Video generation requires an eligible Google API project,
model access, billing where applicable, and supported SDK features.
"""

import asyncio
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from config import settings


class VideoGenerator:
    """Generate video clips through the Google Veo API."""

    def __init__(self):
        if not settings.GOOGLE_API_KEY:
            raise ValueError(
                "GOOGLE_API_KEY is missing. Configure your private .env file."
            )

        self.client = genai.Client(
            api_key=settings.GOOGLE_API_KEY
        )

        self.model = settings.GOOGLE_VIDEO_MODEL

    async def generate_scene(
        self,
        prompt: str,
        output_path: str,
        aspect_ratio: str = "9:16",
        resolution: str = "1080p",
        duration_seconds: int = 8,
        reference_image: str | None = None,
    ) -> dict[str, Any]:
        """Submit a scene generation request and save its output."""

        if not prompt.strip():
            raise ValueError("Video prompt cannot be empty.")

        if duration_seconds <= 0:
            raise ValueError("Duration must be positive.")

        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)

        config_args = {
            "aspect_ratio": aspect_ratio,
            "duration_seconds": duration_seconds,
            "resolution": resolution,
        }

        if reference_image:
            image_path = Path(reference_image)

            if not image_path.exists():
                raise FileNotFoundError(
                    f"Reference image not found: {reference_image}"
                )

            image = types.Image.from_file(
                location=str(image_path)
            )

            operation = await asyncio.to_thread(
                self.client.models.generate_videos,
                model=self.model,
                prompt=prompt,
                image=image,
                config=types.GenerateVideosConfig(**config_args),
            )
        else:
            operation = await asyncio.to_thread(
                self.client.models.generate_videos,
                model=self.model,
                prompt=prompt,
                config=types.GenerateVideosConfig(**config_args),
            )

        operation = await self._wait_for_operation(operation)

        generated_videos = getattr(
            getattr(operation, "response", None),
            "generated_videos",
            None,
        )

        if not generated_videos:
            raise RuntimeError(
                "Video generation completed without a video result."
            )

        generated_video = generated_videos[0]

        await asyncio.to_thread(
            self.client.files.download,
            file=generated_video.video,
        )

        await asyncio.to_thread(
            generated_video.video.save,
            str(destination),
        )

        if not destination.exists() or destination.stat().st_size == 0:
            raise RuntimeError(
                "Video output was not saved successfully."
            )

        return {
            "status": "completed",
            "model": self.model,
            "output_path": str(destination),
            "file_size_bytes": destination.stat().st_size,
        }

    async def _wait_for_operation(
        self,
        operation: Any,
        timeout_seconds: int = 900,
        poll_interval_seconds: int = 10,
    ) -> Any:
        """Wait for the video generation operation to finish."""

        start_time = time.monotonic()

        while not operation.done:
            if time.monotonic() - start_time > timeout_seconds:
                raise TimeoutError(
                    "Video generation timed out."
                )

            await asyncio.sleep(poll_interval_seconds)

            operation = await asyncio.to_thread(
                self.client.operations.get,
                operation,
            )

        if getattr(operation, "error", None):
            raise RuntimeError(
                f"Video generation failed: {operation.error}"
            )

        return operation
        
