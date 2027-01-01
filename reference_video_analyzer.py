import asyncio
import json
import mimetypes
import os
import re
from pathlib import Path
from typing import Any, Dict

from gemini_client import get_gemini_client


class ReferenceVideoAnalyzer:
    """Analyze uploaded reference videos using Google Gemini."""

    SUPPORTED_EXTENSIONS = {
        ".mp4",
        ".mov",
        ".mkv",
        ".webm",
        ".mpeg",
        ".mpg",
    }

    MAX_VIDEO_SIZE_MB = 100
    MAX_WAIT_SECONDS = 300
    POLL_INTERVAL_SECONDS = 5

    def __init__(self):
        self.gemini = get_gemini_client()

    def validate_video(self, video_path: str) -> Path:
        path = Path(video_path).expanduser().resolve()

        if not path.exists():
            raise FileNotFoundError(
                f"Reference video not found: {path}"
            )

        if not path.is_file():
            raise ValueError("The supplied path is not a file.")

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported video extension: {path.suffix}"
            )

        size_mb = path.stat().st_size / (1024 * 1024)

        if size_mb <= 0:
            raise ValueError("The reference video is empty.")

        if size_mb > self.MAX_VIDEO_SIZE_MB:
            raise ValueError(
                f"Video exceeds the {self.MAX_VIDEO_SIZE_MB} MB limit."
            )

        return path

    @staticmethod
    def _get_file_state(uploaded_file: Any) -> str:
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
        """Wait until Gemini finishes processing the uploaded video."""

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

            state = self._get_file_state(current_file)

            if state == "ACTIVE":
                return current_file

            if state == "FAILED":
                raise RuntimeError(
                    "Gemini failed to process the reference video."
                )

            if state == "UNKNOWN":
                raise RuntimeError(
                    "Unable to determine Gemini video processing state."
                )

            await asyncio.sleep(self.POLL_INTERVAL_SECONDS)
            elapsed += self.POLL_INTERVAL_SECONDS

        raise TimeoutError(
            "Timed out while waiting for Gemini to process the video."
        )

    @staticmethod
    def _build_analysis_prompt(
        target_country: str,
        language: str,
        visual_style: str,
        analysis_detail: str,
    ) -> str:

        return f"""
You are a professional video director, cinematographer,
editor, visual storyteller, and AI video production analyst.

Analyze the uploaded reference video carefully.

PRODUCTION TARGET:
- Target country: {target_country}
- Output language: {language}
- Desired visual style: {visual_style}
- Analysis detail: {analysis_detail}

IMPORTANT:
Describe observable details accurately.
Do not invent scenes, dialogue, objects, or camera movements.
When a detail cannot be determined, mark it as unknown.
Create original production guidance. Do not reproduce copyrighted
dialogue, music, or protected creative material.

Return a detailed JSON object with this structure:

{{
  "video_overview": {{
    "summary": "",
    "genre": "",
    "estimated_duration_seconds": null,
    "visual_style": "",
    "aspect_ratio": "",
    "target_audience": ""
  }},
  "scene_analysis": [
    {{
      "scene_number": 1,
      "approximate_start_seconds": null,
      "approximate_end_seconds": null,
      "scene_description": "",
      "location": "",
      "environment": "",
      "background_details": "",
      "characters": [],
      "character_actions": [],
      "facial_expressions": [],
      "camera_angle": "",
      "camera_movement": "",
      "shot_type": "",
      "composition": "",
      "lighting": "",
      "color_palette": "",
      "visual_effects": [],
      "transitions": [],
      "on_screen_text": [],
      "audio_observations": "",
      "editing_notes": ""
    }}
  ],
  "cinematography_analysis": {{
    "camera_language": "",
    "framing_patterns": "",
    "movement_patterns": "",
    "lighting_approach": "",
    "composition_approach": ""
  }},
  "editing_analysis": {{
    "pacing": "",
    "cutting_style": "",
    "transitions": [],
    "effects": [],
    "b_roll_usage": "",
    "text_and_graphics": ""
  }},
  "audio_analysis": {{
    "voiceover_or_dialogue": "",
    "music_style": "",
    "sound_effects": [],
    "ambient_audio": "",
    "audio_timing": ""
  }},
  "retention_analysis": {{
    "opening_hook": "",
    "attention_patterns": "",
    "story_progression": "",
    "ending_strategy": "",
    "improvement_opportunities": []
  }},
  "original_production_blueprint": {{
    "creative_direction": "",
    "recommended_scene_structure": [],
    "camera_instructions": [],
    "lighting_instructions": [],
    "character_consistency_rules": [],
    "audio_direction": "",
    "editing_direction": "",
    "localization_notes": ""
  }},
  "limitations": []
}}

Return valid JSON only.
Do not wrap the response in Markdown code fences.
"""

    @staticmethod
    def _parse_json(response_text: str) -> Dict[str, Any]:
        text = response_text.strip()

        text = re.sub(
            r"^```(?:json)?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(r"\s*```$", "", text)

        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")

            if start == -1 or end == -1 or end <= start:
                raise ValueError(
                    "Gemini did not return a valid JSON object."
                )

            result = json.loads(text[start:end + 1])

        if not isinstance(result, dict):
            raise ValueError(
                "Gemini analysis must be a JSON object."
            )

        return result

    async def analyze_video(
        self,
        video_path: str,
        target_country: str = "USA",
        language: str = "English",
        visual_style: str = "Photorealistic Cinematic",
        analysis_detail: str = "professional",
    ) -> Dict[str, Any]:

        path = self.validate_video(video_path)

        mime_type, _ = mimetypes.guess_type(str(path))

        if not mime_type or not mime_type.startswith("video/"):
            mime_type = "video/mp4"

        uploaded_file = await self.gemini.client.aio.files.upload(
            file=str(path),
            config={"mime_type": mime_type},
        )

        try:
            active_file = await self._wait_until_active(
                uploaded_file
            )

            prompt = self._build_analysis_prompt(
                target_country=target_country,
                language=language,
                visual_style=visual_style,
                analysis_detail=analysis_detail,
            )

            response = await self.gemini.client.aio.models.generate_content(
                model=self.gemini.model,
                contents=[active_file, prompt],
            )

            response_text = getattr(response, "text", None)

            if not response_text:
                raise RuntimeError(
                    "Gemini returned an empty video analysis."
                )

            analysis = self._parse_json(response_text)

            analysis["analysis_metadata"] = {
                "source_file": path.name,
                "target_country": target_country,
                "language": language,
                "visual_style": visual_style,
                "analysis_detail": analysis_detail,
                "analysis_provider": "Google Gemini",
            }

            return analysis

        finally:
            # The uploaded file is retained remotely for now.
            # It can be deleted later after verifying the API
            # cleanup method supported by the installed SDK.
            pass


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze a reference video with Gemini."
    )

    parser.add_argument("video", help="Path to reference video")
    parser.add_argument("--country", default="USA")
    parser.add_argument("--language", default="English")
    parser.add_argument(
        "--style",
        default="Photorealistic Cinematic",
    )
    parser.add_argument(
        "--detail",
        default="professional",
    )
    parser.add_argument(
        "--output",
        default="reference_analysis.json",
    )

    args = parser.parse_args()

    async def main():
        analyzer = ReferenceVideoAnalyzer()

        result = await analyzer.analyze_video(
            video_path=args.video,
            target_country=args.country,
            language=args.language,
            visual_style=args.style,
            analysis_detail=args.detail,
        )

        with open(
            args.output,
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                result,
                file,
                indent=4,
                ensure_ascii=False,
            )

        print("Reference video analysis completed.")
        print("Saved report:", args.output)

    asyncio.run(main())
    
