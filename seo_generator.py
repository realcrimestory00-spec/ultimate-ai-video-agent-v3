
"""
Ultimate AI Video Agent V3
AI-powered SEO and social media metadata generator.
"""

import json
import re
from typing import Any

from gemini_client import GeminiClient


class SEOGenerator:
    """Generate platform-specific video SEO metadata."""

    SUPPORTED_PLATFORMS = [
        "youtube",
        "youtube_shorts",
        "instagram",
        "facebook",
        "tiktok",
    ]

    def __init__(self):
        self.gemini = GeminiClient()

    async def generate_metadata(
        self,
        topic: str,
        script: str,
        platform: str = "youtube",
        target_country: str = "USA",
        language: str = "English",
        target_audience: str = "General audience",
        keywords: list[str] | None = None,
        content_style: str = "Engaging documentary",
    ) -> dict[str, Any]:

        if not topic.strip():
            raise ValueError("Topic cannot be empty.")

        if platform not in self.SUPPORTED_PLATFORMS:
            raise ValueError(
                f"Unsupported platform: {platform}"
            )

        prompt = f"""
You are a professional video SEO strategist.

Create complete SEO metadata for an original video.

TOPIC:
{topic}

VIDEO SCRIPT:
{script}

PLATFORM:
{platform}

TARGET COUNTRY:
{target_country}

LANGUAGE:
{language}

TARGET AUDIENCE:
{target_audience}

CONTENT STYLE:
{content_style}

USER KEYWORDS:
{json.dumps(keywords or [], ensure_ascii=False)}

REQUIREMENTS:

1. Create 5 engaging, accurate video titles.
2. Create one strong primary title.
3. Write a platform-appropriate SEO description.
4. Generate 15 relevant keywords.
5. Generate 15 relevant tags.
6. Generate 10 relevant hashtags.
7. Create 3 thumbnail text options.
8. Create one detailed AI thumbnail image prompt.
9. Suggest a suitable audience hook.
10. Suggest a pinned comment.
11. Include a clear call to action.
12. Localize language and search intent for the target country.
13. Avoid misleading clickbait and unsupported claims.
14. Do not invent facts about the video.
15. Do not promise guaranteed virality or rankings.

Return ONLY valid JSON in this structure:

{{
  "platform": "",
  "target_country": "",
  "language": "",
  "primary_title": "",
  "alternative_titles": [],
  "description": "",
  "keywords": [],
  "tags": [],
  "hashtags": [],
  "thumbnail_text_options": [],
  "thumbnail_image_prompt": "",
  "audience_hook": "",
  "pinned_comment": "",
  "call_to_action": "",
  "seo_notes": []
}}
"""

        response = await self.gemini.generate_text(prompt)

        return self._parse_json(response)

    async def generate_titles(
        self,
        topic: str,
        target_country: str = "USA",
        language: str = "English",
        count: int = 10,
    ) -> list[str]:

        if not topic.strip():
            raise ValueError("Topic cannot be empty.")

        if not 1 <= count <= 30:
            raise ValueError("Count must be between 1 and 30.")

        prompt = f"""
Generate {count} compelling and accurate video titles.

Topic: {topic}
Target country: {target_country}
Language: {language}

Use curiosity, clarity and strong audience relevance.
Avoid false claims and misleading clickbait.

Return only a JSON array of title strings.
"""

        response = await self.gemini.generate_text(prompt)
        data = self._parse_json(response)

        if not isinstance(data, list):
            raise ValueError("Gemini did not return a title list.")

        return [str(title) for title in data]

    async def generate_hashtags(
        self,
        topic: str,
        platform: str = "instagram",
        target_country: str = "USA",
        count: int = 15,
    ) -> list[str]:

        if platform not in self.SUPPORTED_PLATFORMS:
            raise ValueError("Unsupported platform.")

        if not 1 <= count <= 50:
            raise ValueError("Count must be between 1 and 50.")

        prompt = f"""
Generate {count} relevant hashtags for this video.

Topic: {topic}
Platform: {platform}
Target country: {target_country}

Mix broad, niche and topic-specific hashtags.
Avoid irrelevant trending hashtags.

Return only a JSON array of hashtag strings.
"""

        response = await self.gemini.generate_text(prompt)
        data = self._parse_json(response)

        if not isinstance(data, list):
            raise ValueError("Gemini did not return a hashtag list.")

        return [
            tag if str(tag).startswith("#") else f"#{tag}"
            for tag in data
        ]

    async def generate_description(
        self,
        topic: str,
        script: str,
        platform: str = "youtube",
        language: str = "English",
        target_country: str = "USA",
    ) -> str:

        prompt = f"""
Write an SEO-friendly video description.

Topic: {topic}
Script: {script}
Platform: {platform}
Language: {language}
Target country: {target_country}

Requirements:
- Accurate and natural language.
- Strong first two lines.
- Relevant search phrases.
- Clear video summary.
- Natural call to action.
- No fabricated information.

Return only the description text.
"""

        return await self.gemini.generate_text(prompt)

    @staticmethod
    def _parse_json(response: str) -> Any:
        """Parse JSON returned by Gemini."""

        cleaned = response.strip()

        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )

        cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start = cleaned.find("{")
            array_start = cleaned.find("[")

            candidates = [
                position
                for position in (start, array_start)
                if position >= 0
            ]

            if not candidates:
                raise ValueError(
                    "Gemini response did not contain valid JSON."
                )

            start = min(candidates)
            end = max(
                cleaned.rfind("}"),
                cleaned.rfind("]"),
            )

            if end < start:
                raise ValueError("Incomplete JSON response.")

            return json.loads(cleaned[start:end + 1])
            
