"""
Ultimate AI Video Agent V3
Audio and Video Transcription Manager.
"""

import asyncio
import json
import mimetypes
import re
from pathlib import Path
from typing import Any, Optional

from gemini_client import GeminiClient


class TranscriptionManager:
    """Transcribe audio and video files using Gemini."""

    SUPPORTED_EXTENSIONS = {
        ".mp3",
        ".wav",
        ".m4a",
        ".aac",
        ".ogg",
        ".flac",
        ".mp4",
        ".mov",
        ".mkv",
        ".webm",
    }

    MAX_FILE_SIZE_MB = 100

    def __init__(self, output_dir: str = "outputs/transcripts"):
        self.gemini = GeminiClient()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate_media(self, media_path: str) -> Path:
        """Validate the audio or video file."""

        path = Path(media_path)

        if not path.exists() or not path.is_file():
            raise FileNotFoundError(media_path)

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError("Unsupported media format.")

        size_mb = path.stat().st_size / (1024 * 1024)

        if size_mb > self.MAX_FILE_SIZE_MB:
            raise ValueError(
                f"Media exceeds {self.MAX_FILE_SIZE_MB} MB limit."
            )

        return path

    async def transcribe(
        self,
        media_path: str,
        language: str = "English",
        include_timestamps: bool = True,
        identify_speakers: bool = False,
        context: Optional[str] = None,
    ) -> dict[str, Any]:
        """Generate a transcript from audio or video."""

        path = self.validate_media(media_path)

        mime_type = (
            mimetypes.guess_type(path.name)[0]
            or "application/octet-stream"
        )

        uploaded_file = await self.gemini.client.aio.files.upload(
            file=str(path),
            config={"mime_type": mime_type},
        )

        prompt = f"""
You are a professional transcription specialist.

Transcribe the supplied audio or video accurately.

LANGUAGE:
{language}

INCLUDE TIMESTAMPS:
{include_timestamps}

IDENTIFY SPEAKERS:
{identify_speakers}

ADDITIONAL CONTEXT:
{context or "None"}

REQUIREMENTS:

1. Preserve the spoken words accurately.
2. Maintain the original language.
3. Do not translate unless requested.
4. Preserve natural sentence structure.
5. Identify different speakers when distinguishable.
6. Include timestamps where possible.
7. Mark unclear speech as [unclear].
8. Do not invent missing dialogue.
9. Distinguish narration from dialogue when possible.
10. Do not treat background music as spoken words.

IMPORTANT:
Gemini may provide approximate timestamps.
Do not claim word-level timing accuracy unless verified.

Return only valid JSON:

{{
  "language": "",
  "full_transcript": "",
  "segments": [
    {{
      "segment_id": 1,
      "start_time": 0.0,
      "end_time": 5.0,
      "speaker": "Speaker 1",
      "text": "",
      "confidence": "estimated"
    }}
  ],
  "speakers": [],
  "unclear_sections": [],
  "transcription_notes": []
}}
"""

        response = await self.gemini.generate_text(
            prompt,
            video=uploaded_file,
        )

        return self._parse_json(response)

    def export_json(
        self,
        transcript: dict[str, Any],
        output_path: str,
    ) -> str:
        """Export transcript as JSON."""

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        output.write_text(
            json.dumps(
                transcript,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return str(output)

    def export_text(
        self,
        transcript: dict[str, Any],
        output_path: str,
    ) -> str:
        """Export transcript as plain text."""

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        content = transcript.get("full_transcript", "")

        if not content:
            content = "\n".join(
                str(segment.get("text", ""))
                for segment in transcript.get("segments", [])
            )

        output.write_text(content, encoding="utf-8")

        return str(output)

    def create_caption_segments(
        self,
        transcript: dict[str, Any],
        words_per_caption: int = 5,
    ) -> list[dict[str, Any]]:
        """Convert timestamped transcript segments into captions."""

        if words_per_caption <= 0:
            raise ValueError("words_per_caption must be positive.")

        captions = []

        for segment in transcript.get("segments", []):
            text = str(segment.get("text", "")).strip()

            if not text:
                continue

            start = float(segment.get("start_time", 0))
            end = float(segment.get("end_time", start))

            if start < 0 or end < start:
                continue

            words = text.split()

            groups = [
                words[index:index + words_per_caption]
                for index in range(0, len(words), words_per_caption)
            ]

            total_words = len(words)

            for index, group in enumerate(groups):
                group_start = start + (
                    (end - start) * index / len(groups)
                )

                group_end = start + (
                    (end - start) * (index + 1) / len(groups)
                )

                captions.append({
                    "index": len(captions) + 1,
                    "start": round(group_start, 3),
                    "end": round(group_end, 3),
                    "text": " ".join(group),
                    "speaker": segment.get("speaker"),
                })

        return captions

    async def save_transcript(
        self,
        project_id: str,
        transcript: dict[str, Any],
    ) -> str:
        """Save transcript under a project ID."""

        safe_id = re.sub(
            r"[^a-zA-Z0-9_-]",
            "",
            project_id,
        )

        if not safe_id:
            raise ValueError("Invalid project ID.")

        output = self.output_dir / f"{safe_id}_transcript.json"

        return self.export_json(transcript, str(output))

    @staticmethod
    def _parse_json(response: str) -> dict[str, Any]:
        """Parse structured JSON returned by Gemini."""

        cleaned = response.strip()

        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )

        cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            data = json.loads(cleaned)

        except json.JSONDecodeError as exc:
            raise ValueError(
                "Gemini returned invalid transcription JSON."
            ) from exc

        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")

        return data
        
