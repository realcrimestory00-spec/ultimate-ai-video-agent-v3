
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
from gemini_client import build_genai_client


class VideoGenerator:
    """Generate video clips through the Google Veo API."""

    def __init__(self):
        # Video generation has its own backend, project, region and API version.
        # Veo 3.1 is normally accessed through Vertex AI with ADC credentials.
        self.client = build_genai_client(
            backend=settings.GOOGLE_VIDEO_BACKEND,
            location=settings.GOOGLE_VIDEO_LOCATION,
            api_version=settings.GOOGLE_VIDEO_API_VERSION,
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

        if duration_seconds not in (4, 6, 8):
            raise ValueError(
                "Veo 3.1 scene duration must be 4, 6, or 8 seconds."
            )
        if aspect_ratio not in ("9:16", "16:9"):
            raise ValueError("Veo 3.1 supports 9:16 or 16:9 aspect ratios.")
        if resolution not in ("720p", "1080p", "4k"):
            raise ValueError("Resolution must be 720p, 1080p, or 4k.")
        if resolution == "4k" and "veo-3.1-generate" not in self.model:
            raise ValueError("4k output requires veo-3.1-generate-001.")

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
        
