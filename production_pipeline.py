
"""
Ultimate AI Video Agent V3
Main AI Video Production Pipeline Orchestrator.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from project_manager import ProjectManager
from script_generator import ScriptGenerator
from storyboard_generator import StoryboardGenerator
from character_consistency import CharacterConsistency
from voice_generator import VoiceGenerator
from video_generator import VideoGenerator
from audio_manager import AudioManager
from caption_generator import CaptionGenerator
from video_editor import VideoEditor


class ProductionPipeline:
    """Coordinate the complete AI video production workflow."""

    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.project_manager = ProjectManager()
        self.script_generator = ScriptGenerator()
        self.storyboard_generator = StoryboardGenerator()
        self.character_consistency = CharacterConsistency()
        self.voice_generator = VoiceGenerator()
        self.video_generator = VideoGenerator()
        self.audio_manager = AudioManager()
        self.caption_generator = CaptionGenerator()
        self.video_editor = VideoEditor(output_dir)

        self.logger = logging.getLogger("production_pipeline")

    async def create_project(
        self,
        topic: str,
        duration_seconds: int = 60,
        language: str = "English",
        target_country: str = "USA",
        visual_style: str = "Photorealistic Cinematic",
        aspect_ratio: str = "9:16",
        target_audience: str = "General audience",
        voice_style: str = "Natural conversational male",
        character_profile: Optional[dict[str, Any]] = None,
        music_path: Optional[str] = None,
        sound_effects: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Run a complete video production project."""

        if not topic.strip():
            raise ValueError("Topic cannot be empty.")

        if duration_seconds <= 0:
            raise ValueError("Duration must be positive.")

        project_id = str(uuid.uuid4())

        project_dir = self.output_dir / project_id
        scenes_dir = project_dir / "scenes"
        project_dir.mkdir(parents=True, exist_ok=True)
        scenes_dir.mkdir(parents=True, exist_ok=True)

        state = {
            "project_id": project_id,
            "topic": topic,
            "status": "started",
            "current_stage": "initialization",
            "completed_stages": [],
            "errors": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "settings": {
                "duration_seconds": duration_seconds,
                "language": language,
                "target_country": target_country,
                "visual_style": visual_style,
                "aspect_ratio": aspect_ratio,
                "target_audience": target_audience,
                "voice_style": voice_style,
            },
        }

        self._save_state(project_dir, state)

        try:
            # Stage 1: Generate script.
            state["current_stage"] = "script_generation"
            self._save_state(project_dir, state)

            script = await self.script_generator.generate_script(
                topic=topic,
                duration_seconds=duration_seconds,
                language=language,
                target_audience=target_audience,
            )

            self._save_json(project_dir / "script.json", script)
            self._complete_stage(state, "script_generation")

            # Stage 2: Generate storyboard.
            state["current_stage"] = "storyboard_generation"
            self._save_state(project_dir, state)

            storyboard = await self.storyboard_generator.generate_storyboard(
                script=script,
                visual_style=visual_style,
                aspect_ratio=aspect_ratio,
            )

            self._save_json(project_dir / "storyboard.json", storyboard)
            self._complete_stage(state, "storyboard_generation")

            # Stage 3: Character consistency profile.
            if character_profile:
                state["current_stage"] = "character_consistency"
                self._save_state(project_dir, state)

                character_data = (
                    self.character_consistency.create_character_profile(
                        character_profile
                    )
                )

                self._save_json(
                    project_dir / "character_profile.json",
                    character_data,
                )

                self._complete_stage(state, "character_consistency")

            # Stage 4: Generate narration.
            state["current_stage"] = "voice_generation"
            self._save_state(project_dir, state)

            narration_text = self._extract_narration(script)

            voice_result = await self.voice_generator.generate_voice(
                text=narration_text,
                voice_style=voice_style,
                language=language,
            )

            voice_path = self._extract_file_path(voice_result)

            if not voice_path or not Path(voice_path).is_file():
                raise RuntimeError(
                    "Voice generation did not return an accessible audio file."
                )

            self._complete_stage(state, "voice_generation")

            # Stage 5: Generate video scenes.
            state["current_stage"] = "video_generation"
            self._save_state(project_dir, state)

            scene_items = self._extract_scenes(storyboard)

            if not scene_items:
                raise ValueError("Storyboard contains no scenes.")

            generated_scenes = []

            for index, scene in enumerate(scene_items, start=1):
                scene_prompt = self._scene_prompt(scene)

                scene_path = scenes_dir / f"scene_{index:03}.mp4"

                try:
                    result = await self.video_generator.generate_video(
                        prompt=scene_prompt,
                        output_path=str(scene_path),
                    )

                    generated_path = self._extract_file_path(result)

                    if generated_path:
                        generated_path = Path(generated_path)

                        if generated_path.is_file():
                            if generated_path.resolve() != scene_path.resolve():
                                import shutil
                                shutil.copy2(generated_path, scene_path)
                        else:
                            raise RuntimeError(
                                "Generated scene file was not found."
                            )

                    if not scene_path.is_file():
                        raise RuntimeError(
                            f"Scene {index} was not created."
                        )

                    generated_scenes.append(str(scene_path))

                except Exception as exc:
                    state["errors"].append({
                        "stage": "video_generation",
                        "scene": index,
                        "error": str(exc),
                    })

                    self._save_state(project_dir, state)
                    raise

            self._complete_stage(state, "video_generation")

            # Stage 6: Join scenes.
            state["current_stage"] = "scene_concatenation"
            self._save_state(project_dir, state)

            combined_video = await self.video_editor.concatenate_scenes(
                generated_scenes,
                str(project_dir / "combined_video.mp4"),
            )

            self._complete_stage(state, "scene_concatenation")

            # Stage 7: Generate captions.
            state["current_stage"] = "caption_generation"
            self._save_state(project_dir, state)

            caption_segments = (
                self.caption_generator.create_subtitle_segments(
                    narration=narration_text,
                    duration_seconds=duration_seconds,
                    words_per_caption=5,
                )
            )

            subtitle_path = self.caption_generator.generate_srt(
                caption_segments,
                str(project_dir / "captions.srt"),
            )

            self._complete_stage(state, "caption_generation")

            # Stage 8: Mix audio.
            state["current_stage"] = "audio_mixing"
            self._save_state(project_dir, state)

            mixed_audio = await self.audio_manager.mix_audio(
                voice_path=voice_path,
                background_music_path=music_path,
                sound_effects=sound_effects or [],
                output_path=str(project_dir / "mixed_audio.mp3"),
            )

            mixed_audio_path = self._extract_file_path(mixed_audio)

            if not mixed_audio_path:
                mixed_audio_path = str(project_dir / "mixed_audio.mp3")

            if not Path(mixed_audio_path).is_file():
                raise RuntimeError("Mixed audio file was not created.")

            self._complete_stage(state, "audio_mixing")

            # Stage 9: Attach audio.
            state["current_stage"] = "audio_attachment"
            self._save_state(project_dir, state)

            video_with_audio = await self.video_editor.add_audio(
                video_path=combined_video,
                audio_path=mixed_audio_path,
                output_path=str(project_dir / "video_with_audio.mp4"),
            )

            self._complete_stage(state, "audio_attachment")

            # Stage 10: Burn subtitles.
            state["current_stage"] = "subtitle_attachment"
            self._save_state(project_dir, state)

            subtitled_video = await self.video_editor.add_subtitles(
                video_path=video_with_audio,
                subtitle_path=subtitle_path,
                output_path=str(project_dir / "video_with_subtitles.mp4"),
            )

            self._complete_stage(state, "subtitle_attachment")

            # Stage 11: Resize for target aspect ratio.
            state["current_stage"] = "format_conversion"
            self._save_state(project_dir, state)

            formatted_video = await self.video_editor.resize_video(
                video_path=subtitled_video,
                output_path=str(project_dir / "formatted_video.mp4"),
                aspect_ratio=aspect_ratio,
                resolution="1080p",
            )

            self._complete_stage(state, "format_conversion")

            # Stage 12: Final export.
            state["current_stage"] = "final_export"
            self._save_state(project_dir, state)

            final_video = await self.video_editor.export_video(
                video_path=formatted_video,
                output_path=str(project_dir / "final_video.mp4"),
                quality="high",
                fps=30,
            )

            self._complete_stage(state, "final_export")

            state["status"] = "completed"
            state["current_stage"] = "completed"
            state["final_video"] = final_video
            state["finished_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            self._save_state(project_dir, state)

            return {
                "project_id": project_id,
                "status": "completed",
                "final_video": final_video,
                "project_directory": str(project_dir),
                "completed_stages": state["completed_stages"],
                "errors": state["errors"],
            }

        except Exception as exc:
            state["status"] = "failed"
            state["current_stage"] = "failed"
            state["errors"].append({
                "stage": state["current_stage"],
                "error": str(exc),
            })
            state["finished_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            self._save_state(project_dir, state)

            self.logger.exception(
                "Production failed for project %s",
                project_id,
            )

            raise RuntimeError(
                f"Production failed for project {project_id}: {exc}"
            ) from exc

    @staticmethod
    def _extract_narration(script: Any) -> str:
        if isinstance(script, str):
            return script

        if isinstance(script, dict):
            for key in ("full_script", "script", "narration", "voiceover"):
                value = script.get(key)

                if isinstance(value, str) and value.strip():
                    return value

            scenes = script.get("scenes", [])

            if isinstance(scenes, list):
                lines = []

                for scene in scenes:
                    if isinstance(scene, dict):
                        text = (
                            scene.get("narration")
                            or scene.get("voiceover")
                            or scene.get("dialogue")
                            or ""
                        )

                        if text:
                            lines.append(str(text))

                if lines:
                    return "\n".join(lines)

        raise ValueError("Could not extract narration from script.")

    @staticmethod
    def _extract_scenes(storyboard: Any) -> list[dict[str, Any]]:
        if isinstance(storyboard, list):
            return [
                item for item in storyboard
                if isinstance(item, dict)
            ]

        if isinstance(storyboard, dict):
            for key in ("scenes", "storyboard", "shots"):
                value = storyboard.get(key)

                if isinstance(value, list):
                    return [
                        item for item in value
                        if isinstance(item, dict)
                    ]

        return []

    @staticmethod
    def _scene_prompt(scene: dict[str, Any]) -> str:
        parts = []

        for key in (
            "visual_prompt",
            "video_prompt",
            "description",
            "action",
            "camera",
            "lighting",
            "environment",
            "style",
        ):
            value = scene.get(key)

            if isinstance(value, str) and value.strip():
                parts.append(value.strip())

        if not parts:
            parts.append(json.dumps(scene, ensure_ascii=False))

        return "\n".join(parts)

    @staticmethod
    def _extract_file_path(result: Any) -> Optional[str]:
        if isinstance(result, str):
            return result

        if isinstance(result, dict):
            for key in (
                "output_path",
                "file_path",
                "audio_path",
                "video_path",
                "path",
            ):
                value = result.get(key)

                if isinstance(value, str):
                    return value

        return None

    @staticmethod
    def _save_json(path: Path, data: Any):
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )

    @staticmethod
    def _save_state(project_dir: Path, state: dict[str, Any]):
        path = project_dir / "production_state.json"

        path.write_text(
            json.dumps(state, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _complete_stage(self, state: dict[str, Any], stage: str):
        state["completed_stages"].append(stage)
        self._save_state(
            self.output_dir / state["project_id"],
            state,
        )
        
