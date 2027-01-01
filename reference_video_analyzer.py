
"""
Ultimate AI Video Agent V3
Reference Video Analysis Engine for Gemini.
"""

import json
import mimetypes
from pathlib import Path
from typing import Any

from gemini_client import GeminiClient


class ReferenceVideoAnalyzer:
    """Analyze reference videos and create production blueprints."""

    SUPPORTED_EXTENSIONS = {
        ".mp4",
        ".mov",
        ".mkv",
        ".webm",
        ".mpeg",
        ".mpg",
    }

    MAX_VIDEO_SIZE_MB = 100

    def __init__(self, output_dir: str = "outputs/reference_analysis"):
        self.gemini = GeminiClient()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate_video(self, video_path: str) -> Path:
        """Validate reference video file."""

        path = Path(video_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Reference video not found: {video_path}"
            )

        if not path.is_file():
            raise ValueError("Provided path is not a file.")

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise ValueError("Unsupported video format.")

        size_mb = path.stat().st_size / (1024 * 1024)

        if size_mb > self.MAX_VIDEO_SIZE_MB:
            raise ValueError(
                f"Video exceeds {self.MAX_VIDEO_SIZE_MB} MB limit."
            )

        return path

    async def analyze_video(
        self,
        video_path: str,
        target_country: str = "USA",
        language: str = "English",
        visual_style: str = "Photorealistic Cinematic",
        analysis_detail: str = "professional",
    ) -> dict[str, Any]:
        """
        Upload and analyze a reference video with Gemini.

        Actual support depends on the configured Gemini model,
        SDK version, account and video-processing capabilities.
        """

        path = self.validate_video(video_path)

        mime_type = (
            mimetypes.guess_type(path.name)[0]
            or "video/mp4"
        )

        uploaded_file = await self.gemini.client.aio.files.upload(
            file=str(path),
            config={"mime_type": mime_type},
        )

        prompt = f"""
You are a professional cinematographer,
video editor and visual storytelling analyst.

Analyze the supplied reference video.

TARGET COUNTRY:
{target_country}

OUTPUT LANGUAGE:
{language}

DESIRED ORIGINAL VISUAL STYLE:
{visual_style}

ANALYSIS DETAIL:
{analysis_detail}

Analyze the reference video in chronological order.

For every identifiable scene include:

1. Scene number.
2. Approximate start and end time.
3. Scene duration.
4. Location and environment.
5. Background details.
6. Main subjects and characters.
7. Character actions and expressions.
8. Camera angle and framing.
9. Camera movement.
10. Lighting and shadows.
11. Composition and depth.
12. Editing and transitions.
13. Text and caption placement.
14. Music and sound effects.
15. Storytelling and retention purpose.

Also analyze:
- Opening hook.
- Overall narrative structure.
- Pacing.
- Visual consistency.
- Color grading.
- Audio design.
- Ending and call to action.

IMPORTANT COPYRIGHT AND ORIGINALITY RULES:

- Analyze production techniques, not for copying the original.
- Create a new and original production blueprint.
- Do not reproduce copyrighted dialogue, music or distinctive scenes.
- Do not claim exact details when they cannot be observed.
- Mark uncertain timestamps and observations as approximate.
- Do not invent unseen actions or locations.

Return only valid JSON:

{{
  "video_overview": {{
    "estimated_duration": "",
    "content_category": "",
    "visual_style": "",
    "story_structure": "",
    "pacing": "",
    "opening_hook": "",
    "ending": ""
  }},
  "scene_analysis": [
    {{
      "scene_number": 1,
      "start_time": "",
      "end_time": "",
      "duration": "",
      "location": "",
      "environment": "",
      "characters": [],
      "actions": [],
      "expressions": [],
      "camera_angle": "",
      "camera_movement": "",
      "framing": "",
      "lighting": "",
      "composition": "",
      "editing": "",
      "transition": "",
      "captions": "",
      "audio": "",
      "retention_purpose": ""
    }}
  ],
  "cinematography_analysis": [],
  "editing_analysis": [],
  "audio_analysis": [],
  "retention_analysis": [],
  "originality_recommendations": [],
  "new_video_blueprint": {{
    "concept": "",
    "story_direction": "",
    "visual_style": "",
    "scene_plan": [],
    "audio_direction": "",
    "editing_direction": ""
  }},
  "limitations": []
}}
"""

        response = await self.gemini.generate_text(
            prompt,
            video=uploaded_file,
        )

        return self._parse_json(response)

    async def save_analysis(
        self,
        project_id: str,
        analysis: dict[str, Any],
    ) -> str:
        """Save reference video analysis as JSON."""

        safe_id = "".join(
            char for char in project_id
            if char.isalnum() or char in "-_"
        )

        if not safe_id:
            raise ValueError("Invalid project ID.")

        output = self.output_dir / f"{safe_id}_analysis.json"

        output.write_text(
            json.dumps(
                analysis,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return str(output)

    @staticmethod
    def _parse_json(response: str) -> dict[str, Any]:
        """Parse Gemini JSON response."""

        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]

        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()

        try:
            result = json.loads(cleaned)

        except json.JSONDecodeError as exc:
            raise ValueError(
                "Gemini returned invalid reference analysis JSON."
            ) from exc

        if not isinstance(result, dict):
            raise ValueError("Expected a JSON object.")

        return result
        
