
import asyncio
import json
import mimetypes
import os
from pathlib import Path
from typing import Any, Dict, Optional

from gemini_client import get_gemini_client


class TranscriptionManager:
    """Transcribe audio and video files using Google Gemini."""

    SUPPORTED_EXTENSIONS = {
        ".mp3", ".wav", ".m4a", ".aac", ".flac",
        ".ogg", ".mp4", ".mov", ".mkv", ".webm"
    }

    MAX_FILE_SIZE_MB = 100
    MAX_WAIT_SECONDS = 300
    POLL_INTERVAL_SECONDS = 5

    def __init__(self):
        self.gemini = get_gemini_client()

    def validate_file(self, file_path: str) -> Path:
        path = Path(file_path).expanduser().resolve()

        if not path.exists() or not path.is_file():
            raise FileNotFoundError(
                f"Media file not found: {path}"
            )

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported media format: {path.suffix}"
            )

        size_mb = path.stat().st_size / (1024 * 1024)

        if size_mb <= 0:
            raise ValueError("Media file is empty.")

        if size_mb > self.MAX_FILE_SIZE_MB:
            raise ValueError(
                f"File exceeds {self.MAX_FILE_SIZE_MB} MB limit."
            )

        return path

    @staticmethod
    def _file_state(uploaded_file: Any) -> str:
        state = getattr(uploaded_file, "state", None)

        if state is None:
            return "UNKNOWN"

        return str(
            getattr(state, "name", state)
        ).upper().split(".")[-1]

    async def _wait_until_active(
        self,
        uploaded_file: Any,
    ) -> Any:

        file_name = getattr(uploaded_file, "name", None)

        if not file_name:
            raise RuntimeError(
                "Gemini upload did not return a file name."
            )

        elapsed = 0

        while elapsed <= self.MAX_WAIT_SECONDS:
            current_file = await self.gemini.client.aio.files.get(
                name=file_name
            )

            state = self._file_state(current_file)

            if state == "ACTIVE":
                return current_file

            if state == "FAILED":
                raise RuntimeError(
                    "Gemini failed to process the uploaded media."
                )

            if state == "UNKNOWN":
                raise RuntimeError(
                    "Unable to determine uploaded file status."
                )

            await asyncio.sleep(self.POLL_INTERVAL_SECONDS)
            elapsed += self.POLL_INTERVAL_SECONDS

        raise TimeoutError(
            "Timed out waiting for Gemini media processing."
        )

    @staticmethod
    def _transcription_prompt(
        language: str,
        include_timestamps: bool,
        include_speakers: bool,
    ) -> str:

        timestamp_instruction = (
            "Include approximate timestamps in seconds for each segment."
            if include_timestamps
            else "Timestamps are not required."
        )

        speaker_instruction = (
            "Identify distinguishable speakers using labels such as Speaker 1."
            if include_speakers
            else "Speaker identification is not required."
        )

        return f"""
You are a professional transcription specialist.

Transcribe all clearly audible speech in the uploaded media.

Target language: {language}

Instructions:
- Preserve the spoken meaning accurately.
- Do not invent missing words.
- Mark unclear speech as [unclear].
- Distinguish speech from background music and sound effects.
- Do not translate unless necessary to identify the requested language.
- {timestamp_instruction}
- {speaker_instruction}

Return valid JSON only in this structure:

{{
  "language": "",
  "full_transcript": "",
  "segments": [
    {{
      "start_seconds": null,
      "end_seconds": null,
      "speaker": null,
      "text": "",
      "confidence": "approximate"
    }}
  ],
  "audio_observations": {{
    "background_music": "",
    "sound_effects": [],
    "ambient_sound": ""
  }},
  "limitations": []
}}

Timestamps must be approximate if exact timing cannot be established.
Do not claim word-level alignment unless it is actually available.
"""

    @staticmethod
    def _parse_json(response_text: str) -> Dict[str, Any]:
        text = response_text.strip()

        if text.startswith("```"):
            lines = text.splitlines()

            if lines and lines[0].startswith("```"):
                lines = lines[1:]

            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]

            text = "\n".join(lines)

        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")

            if start < 0 or end <= start:
                raise ValueError(
                    "Gemini did not return valid transcription JSON."
                )

            result = json.loads(text[start:end + 1])

        if not isinstance(result, dict):
            raise ValueError("Transcription must be a JSON object.")

        return result

    async def transcribe(
        self,
        file_path: str,
        language: str = "auto",
        include_timestamps: bool = True,
        include_speakers: bool = True,
    ) -> Dict[str, Any]:

        path = self.validate_file(file_path)

        mime_type, _ = mimetypes.guess_type(str(path))

        if not mime_type:
            mime_type = "application/octet-stream"

        uploaded_file = await self.gemini.client.aio.files.upload(
            file=str(path),
            config={"mime_type": mime_type},
        )

        active_file = await self._wait_until_active(
            uploaded_file
        )

        prompt = self._transcription_prompt(
            language=language,
            include_timestamps=include_timestamps,
            include_speakers=include_speakers,
        )

        response = await self.gemini.client.aio.models.generate_content(
            model=self.gemini.model,
            contents=[active_file, prompt],
        )

        response_text = getattr(response, "text", None)

        if not response_text:
            raise RuntimeError(
                "Gemini returned an empty transcription."
            )

        result = self._parse_json(response_text)

        result["metadata"] = {
            "source_file": path.name,
            "language_requested": language,
            "provider": "Google Gemini",
            "timestamps_are_approximate": True,
        }

        return result

    def export_json(
        self,
        transcription: Dict[str, Any],
        output_path: str,
    ) -> str:

        os.makedirs(
            os.path.dirname(output_path) or ".",
            exist_ok=True,
        )

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(
                transcription,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return output_path

    def export_txt(
        self,
        transcription: Dict[str, Any],
        output_path: str,
    ) -> str:

        os.makedirs(
            os.path.dirname(output_path) or ".",
            exist_ok=True,
        )

        lines = [
            transcription.get("full_transcript", "")
        ]

        with open(output_path, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))

        return output_path

    def export_srt(
        self,
        transcription: Dict[str, Any],
        output_path: str,
    ) -> str:

        segments = transcription.get("segments", [])
        subtitle_blocks = []

        def timestamp(seconds: Optional[float]) -> str:
            seconds = max(0.0, float(seconds or 0))

            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            whole_seconds = int(seconds % 60)
            milliseconds = int((seconds % 1) * 1000)

            return (
                f"{hours:02}:"
                f"{minutes:02}:"
                f"{whole_seconds:02},"
                f"{milliseconds:03}"
            )

        for index, segment in enumerate(segments, start=1):
            start = segment.get("start_seconds")
            end = segment.get("end_seconds")
            text = segment.get("text", "").strip()

            if start is None or end is None or not text:
                continue

            subtitle_blocks.append(
                f"{index}\n"
                f"{timestamp(start)} --> {timestamp(end)}\n"
                f"{text}\n"
            )

        os.makedirs(
            os.path.dirname(output_path) or ".",
            exist_ok=True,
        )

        with open(output_path, "w", encoding="utf-8-sig") as file:
            file.write("\n".join(subtitle_blocks))

        return output_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Transcribe media using Google Gemini."
    )

    parser.add_argument("file", help="Audio or video file path")
    parser.add_argument("--language", default="auto")
    parser.add_argument(
        "--output",
        default="transcription.json",
    )

    args = parser.parse_args()

    async def main():
        manager = TranscriptionManager()

        result = await manager.transcribe(
            file_path=args.file,
            language=args.language,
        )

        manager.export_json(result, args.output)

        print("Transcription completed.")
        print("Saved:", args.output)

    asyncio.run(main())
    
        
