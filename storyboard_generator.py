
"""
Ultimate AI Video Agent V3
Professional scene-by-scene storyboard generator.
"""

import json
from typing import Any

from gemini_client import get_gemini_client


class StoryboardGenerator:
    """Convert a video script into a detailed visual storyboard."""

    def __init__(self):
        self.gemini = get_gemini_client()

    async def generate_storyboard(
        self,
        script: dict[str, Any],
        visual_style: str,
        aspect_ratio: str = "9:16",
        target_country: str = "USA",
        location: str = "Choose location based on the story",
        character_reference: str = "Maintain consistent characters",
        environment_reference: str = "Maintain consistent environment",
        camera_style: str = "Cinematic",
        additional_instructions: str = "",
    ) -> dict[str, Any]:
        """Generate a production-ready visual storyboard."""

        if not isinstance(script, dict) or not script:
            raise ValueError("A valid video script is required.")

        if not visual_style or visual_style == "Not selected":
            raise ValueError(
                "Visual style selection is mandatory before storyboard generation."
            )

        system_instruction = """
You are an expert film director, cinematographer,
storyboard artist and AI video production designer.

Create detailed, visually coherent and production-ready storyboards.

Rules:
1. Preserve the original script and its narration.
2. Describe every scene independently and precisely.
3. Maintain character, clothing, face and environment consistency.
4. Adapt architecture, clothing, locations and cultural details
   to the selected target country.
5. Use camera movements that suit the selected visual style.
6. Avoid unnecessary camera changes and continuity errors.
7. Describe lighting, composition, mood and visual details.
8. Return valid JSON only.
"""

        prompt = f"""
Create a complete professional storyboard.

VIDEO SCRIPT:
{json.dumps(script, ensure_ascii=False, indent=2)}

VISUAL STYLE: {visual_style}
ASPECT RATIO: {aspect_ratio}
TARGET COUNTRY: {target_country}
LOCATION: {location}
CHARACTER REFERENCE: {character_reference}
ENVIRONMENT REFERENCE: {environment_reference}
CAMERA STYLE: {camera_style}

ADDITIONAL INSTRUCTIONS:
{additional_instructions}

For every scene provide:

- Scene number and duration
- Original narration
- Visual description
- Location and background
- Character appearance and clothing
- Character actions and facial expressions
- Camera shot type and angle
- Camera movement
- Subject framing and composition
- Lighting and shadows
- Color palette and atmosphere
- Props and environmental details
- B-roll requirements
- On-screen captions and graphics
- Transition into the next scene
- Sound effects and ambient audio
- AI video generation prompt
- Negative prompt describing unwanted visual results

Return JSON in this structure:

{{
    "project_title": "Storyboard title",
    "visual_style": "{visual_style}",
    "aspect_ratio": "{aspect_ratio}",
    "target_country": "{target_country}",
    "global_consistency_rules": {{
        "character_consistency": "Rules",
        "environment_consistency": "Rules",
        "lighting_consistency": "Rules",
        "visual_style_consistency": "Rules"
    }},
    "scenes": [
        {{
            "scene_number": 1,
            "duration_seconds": 10,
            "narration": "Original narration",
            "visual_description": "Detailed visual description",
            "location": "Location",
            "background": "Background details",
            "character": {{
                "appearance": "Character details",
                "clothing": "Clothing",
                "action": "Action",
                "expression": "Facial expression"
            }},
            "cinematography": {{
                "shot_type": "Wide, medium or close-up",
                "camera_angle": "Camera angle",
                "camera_movement": "Movement",
                "framing": "Composition",
                "lighting": "Lighting setup"
            }},
            "visual_details": {{
                "color_palette": "Colors",
                "atmosphere": "Mood",
                "props": ["Prop 1"]
            }},
            "b_roll": [],
            "on_screen_text": "Text",
            "transition": "Transition",
            "audio": {{
                "sound_effects": [],
                "ambient_sound": "Ambient audio"
            }},
            "video_generation_prompt": "Complete generation prompt",
            "negative_prompt": "Unwanted results to avoid"
        }}
    ]
}}

Ensure every scene matches the script duration and narration.
Return valid JSON only, without Markdown code fences.
"""

        response = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.5,
        )

        return self._parse_response(response)

    @staticmethod
    def _parse_response(response: str) -> dict[str, Any]:
        """Parse and validate storyboard JSON."""

        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]

        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]

        try:
            data = json.loads(cleaned.strip())
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Gemini returned invalid storyboard JSON."
            ) from exc

        if not isinstance(data, dict):
            raise ValueError("Storyboard must be a JSON object.")

        if not isinstance(data.get("scenes"), list):
            raise ValueError("Storyboard must contain a scenes list.")

        return data
        
