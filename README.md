# Ultimate AI Video Agent V3 – Gemini Edition

An AI-powered video production system designed around Google Gemini.

The project aims to help creators plan, script, generate, edit, and prepare videos for YouTube, YouTube Shorts, Instagram Reels, Facebook Reels, and TikTok.

---

## Project Overview

Ultimate AI Video Agent V3 is designed as two connected components:

1. **Gemini Agent Skill:** `SKILL.md` provides the instructions and workflow for the Gemini Agent.
2. **Python Backend:** Python modules provide the application logic, API integration, project management, audio processing, video editing, and production pipeline.

The skill file alone does not execute the complete production system. The Python backend and required external services must also be configured.

---

## Main Features

### AI Content Planning
- AI-powered script generation.
- Video topic research and analysis.
- Audience-focused storytelling.
- Hooks and retention-focused structure.
- Scene-by-scene storyboard generation.

### Reference Video Analysis
- Analyze uploaded reference videos.
- Identify visual storytelling techniques.
- Study camera movement, framing, lighting, and editing.
- Generate original production instructions inspired by the analysis.

### Global Localization
- Support for multiple countries and regions.
- Country-specific locations and environments.
- Local language and accent preferences.
- Cultural and audience localization.
- Custom country and localization options.

### Visual Styles
- Photorealistic and cinematic.
- Ultra-realistic and hyperrealistic CGI.
- 2D and 3D animation.
- Anime and manga.
- Documentary and live-action.
- Cartoon and motion graphics.
- Fantasy, science fiction, horror, and historical styles.
- Custom visual styles.

### Video Production
- Scene-based video generation workflow.
- Character consistency instructions.
- Voice generation integration.
- Audio mixing.
- Captions and subtitles.
- Video editing and export.
- Vertical and horizontal video formats.

### YouTube and Social Media
- SEO title generation.
- Video descriptions.
- Keywords, tags, and hashtags.
- Thumbnail concepts and image prompts.
- Platform-oriented content preparation.

---

## Technology Stack

- Python
- Google Gemini API
- Google Veo integration
- FastAPI
- FFmpeg
- Pydantic
- JSON-based project storage

External model access depends on API availability, account permissions, billing, and quotas.

---

## Project Structure

```text
ultimate-ai-video-agent-v3/
│
├── SKILL.md
├── README.md
├── requirements.txt
├── config.py
├── .env.example
├── .gitignore
│
├── main.py
├── gemini_client.py
├── project_manager.py
│
├── script_generator.py
├── storyboard_generator.py
├── style_engine.py
├── country_localization.py
│
├── video_generator.py
├── character_consistency.py
├── voice_generator.py
├── audio_manager.py
│
├── caption_generator.py
├── video_editor.py
├── seo_generator.py
├── thumbnail_generator.py
│
├── topic_researcher.py
├── reference_video_analyzer.py
├── transcription_manager.py
│
└── production_pipeline.py
