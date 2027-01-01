"""
Ultimate AI Video Agent V3
AI Thumbnail Generation Prompt Engine.
"""

import json
from pathlib import Path
from typing import Any

from gemini_client import GeminiClient


class ThumbnailGenerator:
    """Generate professional AI thumbnail prompts and concepts."""

    SUPPORTED_RATIOS = {
        "youtube": "16:9",
        "youtube_shorts": "9:16",
        "instagram": "9:16",
        "facebook": "9:16",
        "tiktok": "9:16",
    }

    def __init__(self, output_dir: str = "outputs/thumbnails"):
        self.gemini = GeminiClient()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def generate_thumbnail_concepts(
        self,
        topic: str,
        script: str,
        platform: str = "youtube",
        visual_style: str = "Photorealistic Cinematic",
        target_country: str = "USA",
        language: str = "English",
        brand_style: str = "Professional",
        reference_description: str | None = None,
    ) -> dict[str, Any]:

        if not topic.strip():
            raise ValueError("Topic cannot be empty.")

        if platform not in self.SUPPORTED_RATIOS:
            raise ValueError("Unsupported platform.")

        ratio = self.SUPPORTED_RATIOS[platform]

        prompt = f"""
You are a professional thumbnail art director.

Create thumbnail concepts for an original video.

TOPIC:
{topic}

SCRIPT:
{script}

PLATFORM:
{platform}

ASPECT RATIO:
{ratio}

VISUAL STYLE:
{visual_style}

TARGET COUNTRY:
{target_country}

LANGUAGE:
{language}

BRAND STYLE:
{brand_style}

REFERENCE DESCRIPTION:
{reference_description or "No reference provided"}

REQUIREMENTS:

1. Generate 3 different thumbnail concepts.
2. Each concept must have a powerful visual composition.
3. Use a clear focal subject.
4. Use strong contrast and readable visual hierarchy.
5. Keep text short and mobile-friendly.
6. Use culturally appropriate environments and details.
7. Match the selected visual style.
8. Avoid clutter and unnecessary objects.
9. Do not invent facts or misleading visual claims.
10. Do not copy another creator's copyrighted thumbnail.
11. Make each concept visually distinct.
12. Include subject position, background, lighting, colors,
    camera framing and text placement.

Return ONLY valid JSON:

{{
  "platform": "",
  "aspect_ratio": "",
  "visual_style": "",
  "concepts": [
    {{
      "concept_name": "",
      "thumbnail_text": "",
      "visual_description": "",
      "composition": "",
      "lighting": "",
      "color_palette": "",
      "subject_position": "",
      "background": "",
      "camera_framing": "",
      "image_generation_prompt": "",
      "negative_prompt": ""
    }}
  ],
  "recommended_concept": "",
  "design_notes": []
}}
"""

        response = await self.gemini.generate_text(prompt)

        return self._parse_json(response)

    async def generate_image_prompt(
        self,
        topic: str,
        thumbnail_text: str,
        visual_style: str = "Photorealistic Cinematic",
        aspect_ratio: str = "16:9",
        target_country: str = "USA",
    ) -> str:

        prompt = f"""
Create a detailed AI image-generation prompt for a video thumbnail.

Topic: {topic}
Thumbnail text: {thumbnail_text}
Visual style: {visual_style}
Aspect ratio: {aspect_ratio}
Target country: {target_country}

Include:
- Main subject and expression.
- Background and environment.
- Composition and framing.
- Lighting and shadows.
- Color grading.
- Depth and visual hierarchy.
- Text placement and readability.
- Realistic visual details.
- Negative prompt.

Keep the thumbnail original and visually compelling.

Return only the final image-generation prompt.
"""

        return await self.gemini.generate_text(prompt)

    async def save_thumbnail_prompt(
        self,
        project_id: str,
        prompt_data: dict[str, Any],
    ) -> str:

        if not project_id.strip():
            raise ValueError("Project ID cannot be empty.")

        safe_id = "".join(
            char for char in project_id
            if char.isalnum() or char in "-_"
        )

        if not safe_id:
            raise ValueError("Invalid project ID.")

        output = self.output_dir / f"{safe_id}_thumbnail.json"

        output.write_text(
            json.dumps(
                prompt_data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return str(output)

    @staticmethod
    def _parse_json(response: str) -> dict[str, Any]:
        """Parse JSON response from Gemini."""

        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]

        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Gemini returned invalid thumbnail JSON."
            ) from exc

        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")

        return data
        
