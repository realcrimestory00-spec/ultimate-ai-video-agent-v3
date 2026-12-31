"""
Ultimate AI Video Agent V3
AI-powered video script generator.
"""

import json
from typing import Any

from gemini_client import get_gemini_client


class ScriptGenerator:
    """Generate professional video scripts using Gemini."""

    def __init__(self):
        self.gemini = get_gemini_client()

    async def generate_script(
        self,
        topic: str,
        duration_seconds: int = 60,
        language: str = "English",
        target_country: str = "USA",
        target_audience: str = "General audience",
        platform: str = "YouTube Shorts",
        tone: str = "Engaging and conversational",
        visual_style: str = "Not selected",
        additional_instructions: str = "",
    ) -> dict[str, Any]:
        """Generate a structured video script."""

        if not topic.strip():
            raise ValueError("Topic cannot be empty.")

        if duration_seconds <= 0:
            raise ValueError("Duration must be greater than zero.")

        system_instruction = """
You are a professional video scriptwriter and storytelling expert.

Create original, engaging and production-ready video scripts.

Rules:
1. Start with a powerful audience-specific hook.
2. Keep narration natural and easy to speak.
3. Maintain audience retention throughout the video.
4. Use accurate information. Never invent facts or statistics.
5. Adapt language, examples and cultural context to the target country.
6. Respect the requested duration.
7. Create a satisfying ending and clear call to action when appropriate.
8. Do not copy copyrighted scripts.
9. Return valid JSON only.
"""

        prompt = f"""
Create a complete video script with these requirements:

TOPIC: {topic}
DURATION: {duration_seconds} seconds
LANGUAGE: {language}
TARGET COUNTRY: {target_country}
TARGET AUDIENCE: {target_audience}
PLATFORM: {platform}
TONE: {tone}
VISUAL STYLE: {visual_style}
ADDITIONAL INSTRUCTIONS: {additional_instructions}

Return this JSON structure:

{{
    "title": "Video title",
    "topic": "{topic}",
    "language": "{language}",
    "target_country": "{target_country}",
    "duration_seconds": {duration_seconds},
    "hook": "Opening hook",
    "introduction": "Introduction",
    "full_narration": "Complete narration",
    "scenes": [
        {{
            "scene_number": 1,
            "duration_seconds": 10,
            "narration": "Spoken dialogue",
            "visual_description": "What viewers see",
            "on_screen_text": "Caption or text",
            "retention_purpose": "Why this scene keeps viewers watching"
        }}
    ],
    "ending": "Closing line",
    "call_to_action": "Optional CTA"
}}

Important:
- Scene durations must add up to the requested total duration.
- The narration must fit the requested duration at a natural speaking speed.
- Divide the script into logical scenes.
- Return valid JSON without Markdown code fences.
"""

        response = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.7,
        )

        return self._parse_response(response)

    @staticmethod
    def _parse_response(response: str) -> dict[str, Any]:
        """Parse Gemini JSON response safely."""

        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]

        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]

        try:
            result = json.loads(cleaned.strip())
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Gemini returned invalid JSON. Please retry."
            ) from exc

        if not isinstance(result, dict):
            raise ValueError("Script response must be a JSON object.")

        if "full_narration" not in result:
            raise ValueError("Generated script is missing narration.")

        return result
        
