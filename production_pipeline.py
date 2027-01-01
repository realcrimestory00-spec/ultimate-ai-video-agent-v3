"""Async orchestration for the Ultimate AI Video Agent V3."""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class PipelineError(RuntimeError):
    """Raised when a required production stage fails."""


class ProductionPipeline:
    """Run script → storyboard → voice/video → edit → quality control."""

    METHOD_ALIASES = {
        "script": ("generate_script", "create_script"),
        "storyboard": ("generate_storyboard", "create_storyboard"),
        "character": ("create_character", "create_character_profile", "generate_character_profile", "build_character_profile"),
        "voice": ("generate_voice", "generate_speech", "create_voice"),
        "video": ("generate_scene", "generate_video", "create_video"),
        "audio": ("mix_audio", "combine_audio", "create_audio_mix"),
        "captions": ("generate_captions", "create_captions", "generate_subtitles"),
        "editor": ("concatenate_scenes", "export_video", "edit_video", "assemble_video"),
    }

    @staticmethod
    def _invoke(method: Any, context: dict[str, Any]) -> Any:
        """Synchronous signature-aware invocation helper retained for integrations."""
        signature = inspect.signature(method)
        accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in signature.parameters.values())
        supplied = context if accepts_kwargs else {k: v for k, v in context.items() if k in signature.parameters}
        missing = [
            name for name, p in signature.parameters.items()
            if p.default is inspect.Parameter.empty
            and p.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
            and name not in supplied
        ]
        if missing:
            raise PipelineError(f"{method.__qualname__} requires arguments: {missing}")
        return method(**supplied)

    def __init__(self, output_dir: str = "outputs", dependencies: dict[str, Any] | None = None):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.dependencies = dependencies or {}
        self.results: dict[str, Any] = {}
        self.errors: list[dict[str, str]] = []
        self.project_id: str | None = None

    def _dependency(self, key: str, module_name: str, class_name: str) -> Any:
        if key not in self.dependencies:
            import importlib
            module = importlib.import_module(module_name)
            self.dependencies[key] = getattr(module, class_name)()
        return self.dependencies[key]

    @staticmethod
    async def _call(method: Any, **kwargs: Any) -> Any:
        """Call sync or async module methods using only supported arguments."""
        signature = inspect.signature(method)
        accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in signature.parameters.values())
        supplied = kwargs if accepts_kwargs else {k: v for k, v in kwargs.items() if k in signature.parameters}
        missing = [
            name for name, p in signature.parameters.items()
            if p.default is inspect.Parameter.empty
            and p.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
            and name not in supplied
        ]
        if missing:
            raise PipelineError(f"{method.__qualname__} requires unsupported inputs: {missing}")
        result = method(**supplied)
        return await result if inspect.isawaitable(result) else result

    @staticmethod
    def _text(script: Any) -> str:
        if isinstance(script, str):
            return script
        if isinstance(script, dict):
            for key in ("full_narration", "narration", "script", "text"):
                value = script.get(key)
                if value:
                    return str(value)
        raise PipelineError("Script generator returned no narration text.")

    @staticmethod
    def _path(value: Any) -> str:
        if isinstance(value, str):
            return value
        if isinstance(value, dict):
            for key in ("output_path", "file_path", "path"):
                if value.get(key):
                    return str(value[key])
        raise PipelineError(f"Generator did not return an output path: {value!r}")

    def _save_report(self, status: str) -> str:
        path = self.output_dir / f"{self.project_id or 'production'}_report.json"
        report = {
            "project_id": self.project_id,
            "status": status,
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "results": self.results,
            "errors": self.errors,
        }
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        return str(path)

    async def run_async(
        self,
        topic: str | None = None,
        visual_style: str | None = None,
        reference_video_path: str | None = None,
        project_id: str | None = None,
        country: str = "USA",
        language: str = "English",
        voice_accent: str = "American English",
        aspect_ratio: str = "9:16",
        duration: int = 60,
        platform: str = "YouTube Shorts",
        custom_instructions: str = "",
        generate_seo: bool = True,
        run_quality_check: bool = True,
        **options: Any,
    ) -> dict[str, Any]:
        if not topic and not reference_video_path:
            raise ValueError("Provide a topic or a reference video path.")
        if topic and reference_video_path:
            raise ValueError("Choose either topic or reference video, not both.")
        if reference_video_path:
            raise ValueError("Reference-video mode is not yet connected to the production pipeline.")
        if not topic or not topic.strip():
            raise ValueError("A non-empty topic is required.")
        if not visual_style or not visual_style.strip():
            raise ValueError("A visual style must be selected.")
        if duration <= 0:
            raise ValueError("Duration must be greater than zero.")

        self.project_id = project_id or datetime.now().strftime("video_%Y%m%d_%H%M%S")
        self.results = {}
        self.errors = []
        work_dir = self.output_dir / self.project_id
        work_dir.mkdir(parents=True, exist_ok=True)

        try:
            script_gen = self._dependency("script", "script_generator", "ScriptGenerator")
            script = await self._call(
                script_gen.generate_script,
                topic=topic,
                duration_seconds=duration,
                language=language,
                target_country=country,
                platform=platform,
                visual_style=visual_style,
                additional_instructions=custom_instructions,
            )
            narration = self._text(script)
            self.results["script"] = script

            storyboard_gen = self._dependency("storyboard", "storyboard_generator", "StoryboardGenerator")
            storyboard = await self._call(
                storyboard_gen.generate_storyboard,
                script=script,
                visual_style=visual_style,
                aspect_ratio=aspect_ratio,
                target_country=country,
                additional_instructions=custom_instructions,
            )
            scenes = storyboard.get("scenes", []) if isinstance(storyboard, dict) else []
            if not scenes:
                raise PipelineError("Storyboard contains no scenes.")
            self.results["storyboard"] = storyboard

            voice_gen = self._dependency("voice", "voice_generator", "VoiceGenerator")
            voice_result = await self._call(
                voice_gen.generate_voice,
                text=narration,
                output_path=str(work_dir / "voice.wav"),
                language=language,
                accent=voice_accent,
            )
            voice_path = self._path(voice_result)
            self.results["voice"] = voice_result

            video_gen = self._dependency("video", "video_generator", "VideoGenerator")
            scene_paths: list[str] = []
            for index, scene in enumerate(scenes, start=1):
                prompt = scene.get("video_generation_prompt") or scene.get("visual_description")
                if not prompt:
                    raise PipelineError(f"Storyboard scene {index} has no video prompt.")
                scene_duration = int(scene.get("duration_seconds", 8) or 8)
                scene_duration = min(max(scene_duration, 4), 8)
                result = await self._call(
                    video_gen.generate_scene,
                    prompt=str(prompt),
                    output_path=str(work_dir / f"scene_{index:03d}.mp4"),
                    aspect_ratio=aspect_ratio,
                    duration_seconds=scene_duration,
                    reference_image=options.get("reference_image"),
                )
                scene_paths.append(self._path(result))
                self.results[f"scene_{index}"] = result

            editor = self._dependency("editor", "video_editor", "VideoEditor")
            joined_path = await self._call(
                editor.concatenate_scenes,
                scene_paths=scene_paths,
                output_path=str(work_dir / "joined.mp4"),
            )

            audio_manager = self._dependency("audio", "audio_manager", "AudioManager")
            mixed_audio = await self._call(
                audio_manager.mix_audio,
                voice_path=voice_path,
                output_path=str(work_dir / "mixed_audio.m4a"),
                background_music_path=options.get("background_music_path"),
                sound_effects=options.get("sound_effects"),
            )
            audio_path = self._path(mixed_audio)
            with_audio = await self._call(
                editor.add_audio,
                video_path=str(joined_path),
                audio_path=audio_path,
                output_path=str(work_dir / "with_audio.mp4"),
            )

            caption_gen = self._dependency("captions", "caption_generator", "CaptionGenerator")
            segments = caption_gen.create_subtitle_segments(narration, float(duration))
            srt_path = caption_gen.generate_srt(segments, str(work_dir / "captions.srt"))
            subtitled = await self._call(
                editor.add_subtitles,
                video_path=str(with_audio),
                subtitle_path=str(srt_path),
                output_path=str(work_dir / "with_captions.mp4"),
            )
            final_path = await self._call(
                editor.export_video,
                video_path=str(subtitled),
                output_path=str(self.output_dir / f"{self.project_id}.mp4"),
            )
            self.results["final_video"] = str(final_path)

            if generate_seo:
                seo_gen = self._dependency("seo", "seo_generator", "SEOGenerator")
                platform_key = platform.lower().replace(" ", "_")
                if platform_key not in seo_gen.SUPPORTED_PLATFORMS:
                    platform_key = "youtube_shorts" if "short" in platform_key else "youtube"
                self.results["seo"] = await self._call(
                    seo_gen.generate_metadata,
                    topic=topic,
                    script=narration,
                    platform=platform_key,
                    target_country=country,
                    language=language,
                )

            if run_quality_check:
                checker = self._dependency("quality", "quality_checker", "VideoQualityChecker")
                quality = checker.check(str(final_path), aspect_ratio=aspect_ratio)
                self.results["quality"] = quality
                if not quality.get("passed", False):
                    raise PipelineError(f"Final video failed quality checks: {quality.get('failed_checks', [])}")

            report_path = self._save_report("completed")
            return {
                "success": True,
                "status": "completed",
                "project_id": self.project_id,
                "final_video": str(final_path),
                "report_path": report_path,
                "results": self.results,
                "errors": [],
            }
        except Exception as exc:
            logger.exception("Production pipeline failed")
            self.errors.append({"stage": "production", "error": str(exc)})
            report_path = self._save_report("failed")
            return {
                "success": False,
                "status": "failed",
                "project_id": self.project_id,
                "error": str(exc),
                "completed_stages": list(self.results),
                "report_path": report_path,
                "results": self.results,
                "errors": self.errors,
            }

    def run(self, topic: str | dict[str, Any] | None = None, visual_style: str | None = None, **kwargs: Any) -> dict[str, Any]:
        """Synchronous wrapper; accepts either topic/style or a legacy config dict."""
        legacy_config = isinstance(topic, dict)
        if legacy_config:
            config = dict(topic)
            config.update(kwargs)
            topic = config.pop("topic", None)
            visual_style = config.pop("visual_style", config.pop("style", visual_style))
            kwargs = config
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            try:
                return asyncio.run(self.run_async(topic, visual_style, **kwargs))
            except (ValueError, TypeError) as exc:
                if not legacy_config:
                    raise
                self.errors = [{"stage": "validation", "error": str(exc)}]
                self.results = {}
                self.project_id = None
                report_path = self._save_report("failed")
                return {
                    "success": False,
                    "status": "failed",
                    "error": str(exc),
                    "report_path": report_path,
                    "results": {},
                    "errors": self.errors,
                }
        raise RuntimeError("Use 'await run_async(...)' from an async application.")

    def create_video(self, topic: str | None = None, visual_style: str | None = None, **kwargs: Any) -> dict[str, Any]:
        """Backward-compatible alias for run()."""
        return self.run(topic, visual_style, **kwargs)
