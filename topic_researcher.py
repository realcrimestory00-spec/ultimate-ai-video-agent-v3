"""
Ultimate AI Video Agent V3
AI Topic Research and Content Idea Engine.
"""

import json
import re
from typing import Any

from gemini_client import GeminiClient


class TopicResearcher:
    """Generate and evaluate video topic ideas using Gemini."""

    CONTENT_CATEGORIES = [
        "History",
        "Science",
        "Technology",
        "Artificial Intelligence",
        "Psychology",
        "Money",
        "Finance",
        "Education",
        "Mystery",
        "Documentary",
        "Facts",
        "Motivation",
        "Health",
        "Business",
        "Lifestyle",
        "Entertainment",
    ]

    PLATFORMS = [
        "youtube",
        "youtube_shorts",
        "instagram",
        "facebook",
        "tiktok",
    ]

    def __init__(self):
        self.gemini = GeminiClient()

    async def generate_topic_ideas(
        self,
        category: str,
        target_country: str = "USA",
        language: str = "English",
        platform: str = "youtube_shorts",
        target_audience: str = "General audience",
        count: int = 15,
        content_style: str = "Engaging documentary",
    ) -> dict[str, Any]:

        if not category.strip():
            raise ValueError("Category cannot be empty.")

        if platform not in self.PLATFORMS:
            raise ValueError("Unsupported platform.")

        if not 1 <= count <= 50:
            raise ValueError("Count must be between 1 and 50.")

        prompt = f"""
You are a professional content research strategist.

Generate {count} original video topic ideas.

CATEGORY:
{category}

TARGET COUNTRY:
{target_country}

LANGUAGE:
{language}

PLATFORM:
{platform}

TARGET AUDIENCE:
{target_audience}

CONTENT STYLE:
{content_style}

For every topic include:

1. Topic title.
2. Central idea.
3. Audience curiosity factor.
4. Suggested opening hook.
5. Why the audience may find it interesting.
6. Suggested video duration.
7. Difficulty of research.
8. Potential evergreen value.
9. Suggested keywords.

IMPORTANT:

- Do not claim a topic is currently trending without live evidence.
- Do not fabricate search volume or view statistics.
- Prioritize original angles and useful information.
- Consider the culture and interests of the target country.
- Avoid misleading or sensational claims.
- Separate factual topics from speculative concepts.

Return only valid JSON:

{{
  "category": "",
  "target_country": "",
  "platform": "",
  "topic_ideas": [
    {{
      "title": "",
      "central_idea": "",
      "curiosity_factor": "",
      "opening_hook": "",
      "audience_value": "",
      "suggested_duration": "",
      "research_difficulty": "",
      "evergreen_potential": "",
      "keywords": []
    }}
  ]
}}
"""

        response = await self.gemini.generate_text(prompt)

        return self._parse_json(response)

    async def analyze_topic(
        self,
        topic: str,
        target_country: str = "USA",
        target_audience: str = "General audience",
        platform: str = "youtube",
    ) -> dict[str, Any]:

        if not topic.strip():
            raise ValueError("Topic cannot be empty.")

        prompt = f"""
Analyze this video topic as a professional content strategist.

TOPIC:
{topic}

TARGET COUNTRY:
{target_country}

TARGET AUDIENCE:
{target_audience}

PLATFORM:
{platform}

Analyze:

- Audience relevance.
- Curiosity and emotional appeal.
- Content originality.
- Educational or entertainment value.
- Research requirements.
- Possible factual risks.
- Storytelling opportunities.
- Strong opening hooks.
- Suggested video structure.
- SEO opportunities.
- Potential weaknesses.

Do not invent current popularity statistics.

Return only valid JSON:

{{
  "topic": "",
  "audience_relevance": "",
  "curiosity_score": 0,
  "originality_score": 0,
  "storytelling_potential": "",
  "research_requirements": [],
  "factual_risks": [],
  "opening_hooks": [],
  "video_structure": [],
  "seo_opportunities": [],
  "weaknesses": [],
  "recommendation": ""
}}

Scores must be integers between 1 and 10.
"""

        response = await self.gemini.generate_text(prompt)

        return self._parse_json(response)

    async def generate_research_questions(
        self,
        topic: str,
        target_country: str = "USA",
        count: int = 12,
    ) -> list[str]:

        if not 1 <= count <= 30:
            raise ValueError("Count must be between 1 and 30.")

        prompt = f"""
Generate {count} important research questions
for an accurate video documentary.

Topic: {topic}
Target country: {target_country}

Include questions about:
- Historical or factual background.
- Important dates and people.
- Evidence and credible sources.
- Different perspectives.
- Common misconceptions.
- Audience-interesting details.

Do not answer the questions.
Return only a JSON array of strings.
"""

        response = await self.gemini.generate_text(prompt)
        data = self._parse_json(response)

        if not isinstance(data, list):
            raise ValueError("Expected a JSON list.")

        return [str(item) for item in data]

    async def create_topic_brief(
        self,
        topic: str,
        target_country: str = "USA",
        language: str = "English",
        target_audience: str = "General audience",
    ) -> dict[str, Any]:

        prompt = f"""
Create a professional video research brief.

Topic: {topic}
Target country: {target_country}
Language: {language}
Audience: {target_audience}

Include:
- Topic overview.
- Main research objectives.
- Key questions.
- Suggested narrative direction.
- Important facts that require verification.
- Possible sources to consult.
- Potential audience hook.
- Suggested conclusion.

Never fabricate citations, sources or facts.

Return only valid JSON:

{{
  "topic": "",
  "overview": "",
  "research_objectives": [],
  "key_questions": [],
  "narrative_direction": "",
  "facts_to_verify": [],
  "suggested_source_types": [],
  "opening_hook": "",
  "conclusion_direction": ""
}}
"""

        response = await self.gemini.generate_text(prompt)

        return self._parse_json(response)

    @staticmethod
    def _parse_json(response: str) -> Any:
        """Extract and parse JSON from Gemini output."""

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
            start_positions = [
                position
                for position in (
                    cleaned.find("{"),
                    cleaned.find("["),
                )
                if position >= 0
            ]

            if not start_positions:
                raise ValueError("No JSON found in Gemini response.")

            start = min(start_positions)
            end = max(
                cleaned.rfind("}"),
                cleaned.rfind("]"),
            )

            if end < start:
                raise ValueError("Incomplete JSON response.")

            return json.loads(cleaned[start:end + 1])
            
