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


    async def run_zero_cost(
        self,
        topic: str,
        project_id: str | None = None,
        aspect_ratio: str = "9:16",
        duration: int = 30,
        fps: int = 30,
    ) -> dict[str, Any]:
        """Create a real text-card MP4 locally without any API or paid service."""
        import shutil
        import subprocess
        import textwrap
        from PIL import Image, ImageDraw, ImageFont

        if not topic or not topic.strip():
            raise ValueError("A non-empty topic is required.")
        if aspect_ratio not in ("9:16", "16:9"):
            raise ValueError("aspect_ratio must be 9:16 or 16:9.")
        if duration < 5 or duration > 300:
            raise ValueError("duration must be between 5 and 300 seconds.")
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg is required. Install it and retry.")

        self.project_id = project_id or datetime.now().strftime("zero_cost_%Y%m%d_%H%M%S")
        self.results = {}
        self.errors = []
        work_dir = self.output_dir / self.project_id
        work_dir.mkdir(parents=True, exist_ok=True)
        width, height = (1080, 1920) if aspect_ratio == "9:16" else (1920, 1080)

        # Honest, topic-led storyboard: no fabricated facts or external model claims.
        cards = [
            ("THE BIG QUESTION", f"What should you understand about {topic.strip()}?"),
            ("START WITH THE BASICS", f"First, define {topic.strip()} clearly. What does it mean, and why does it matter?"),
            ("LOOK CLOSER", f"The important part is not just the surface. Examine the causes, context, and consequences of {topic.strip()}."),
            ("WHAT TO REMEMBER", f"Separate verified information from assumptions. Check reliable sources before accepting a claim about {topic.strip()}."),
            ("THE TAKEAWAY", f"A better understanding of {topic.strip()} starts with curiosity, evidence, and clear thinking."),
            ("KEEP LEARNING", "Follow for more clear, practical explainers. Save this video and share it with someone who may find it useful."),
        ]
        try:
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            bold_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            title_font = ImageFont.truetype(bold_path, max(36, width // 20))
            body_font = ImageFont.truetype(font_path, max(28, width // 30)) 
        except Exception:
            title_font = ImageFont.load_default()
            body_font = ImageFont.load_default()

        scene_paths = []
        per_scene = duration / len(cards)
        for index, (heading, body) in enumerate(cards, 1):
            image = Image.new("RGB", (width, height), (10, 14, 24))
            draw = ImageDraw.Draw(image)
            # Subtle horizontal bands provide depth without external image assets.
            for y in range(height):
                shade = int(12 + 18 * y / height)
                draw.line((0, y, width, y), fill=(shade, shade + 3, shade + 12))
            margin = int(width * 0.09)
            draw.rounded_rectangle(
                (margin, int(height * 0.18), width - margin, int(height * 0.82)),
                radius=36, outline=(190, 155, 85), width=4
            )
            draw.text((margin + 35, int(height * 0.25)), f"01 / 06  •  {index:02d}", font=body_font, fill=(205, 175, 115))
            title_y = int(height * 0.34)
            draw.text((margin + 35, title_y), heading, font=title_font, fill=(255, 220, 150))
            max_chars = max(18, int(width / max(18, width // 24)))
            wrapped = textwrap.fill(body, width=max_chars)
            draw.multiline_text(
                (margin + 35, title_y + int(height * 0.12)),
                wrapped, font=body_font, fill=(245, 247, 250),
                spacing=18
            )
            draw.text((margin + 35, int(height * 0.75)), "ZERO-COST VIDEO • TEXT-BASED VISUALS", font=body_font, fill=(160, 170, 190))
            png_path = work_dir / f"card_{index:02d}.png"
            image.save(png_path)
            clip_path = work_dir / f"scene_{index:02d}.mp4"
            command = [
                ffmpeg, "-y", "-loop", "1", "-i", str(png_path),
                "-t", f"{per_scene:.3f}", "-r", str(fps),
                "-vf", f"scale={width}:{height},format=yuv420p",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                "-an", str(clip_path)
            ]
            process = await asyncio.create_subprocess_exec(
                *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await process.communicate()
            if process.returncode != 0:
                raise RuntimeError(stderr.decode(errors="replace")[-3000:])
            scene_paths.append(str(clip_path))

        # Generate natural American English narration with Microsoft's free
        # Edge Neural TTS voice. This needs internet access but no API key.
        narration_lines = [
            f"Have you ever wondered about {topic.strip()}?",
            f"Start with the basics. Understand what {topic.strip()} really means.",
            "Look beyond the surface. Ask what causes it and why it matters.",
            "Check reliable information. Separate facts from assumptions.",
            "The key lesson is to stay curious and think clearly.",
            "Follow for more practical explainers. Keep learning every day.",
        ]
        narration_text = " ".join(narration_lines)
        narration_file = work_dir / "narration.txt"
        narration_file.write_text(narration_text, encoding="utf-8")
        voice_path = work_dir / "narration.mp3"
        edge_tts = shutil.which("edge-tts")
        if not edge_tts:
            raise RuntimeError("The free Edge Neural TTS engine is missing. Install requirements.txt.")
        voice_process = await asyncio.create_subprocess_exec(
            edge_tts, "--voice", "en-US-GuyNeural", "--rate=+0%",
            "--text", narration_text, "--write-media", str(voice_path),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        _, voice_stderr = await voice_process.communicate()
        if voice_process.returncode != 0 or not voice_path.exists() or voice_path.stat().st_size < 1000:
            raise RuntimeError(voice_stderr.decode(errors="replace")[-3000:])

        editor = self._dependency("editor", "video_editor", "VideoEditor")
        joined = await self._call(
            editor.concatenate_scenes,
            scene_paths=scene_paths,
            output_path=str(work_dir / "joined.mp4"),
        )

        # Burn timed captions and fit the voice track to the requested duration.
        srt_path = work_dir / "captions.srt"
        def srt_time(seconds: float) -> str:
            milliseconds = int(round(seconds * 1000))
            hours, remainder = divmod(milliseconds, 3600000)
            minutes, remainder = divmod(remainder, 60000)
            whole_seconds, millis = divmod(remainder, 1000)
            return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{millis:03d}"
        caption_blocks = []
        for index, line in enumerate(narration_lines):
            start_time = duration * index / len(narration_lines)
            end_time = duration * (index + 1) / len(narration_lines)
            caption_blocks.append(
                f"{index + 1}\n{srt_time(start_time)} --> {srt_time(end_time)}\n{line}"
            )
        srt_path.write_text("\n\n".join(caption_blocks) + "\n", encoding="utf-8")

        voiced_path = work_dir / "voiced.mp4"
        audio_command = [
            ffmpeg, "-y", "-i", str(joined), "-i", str(voice_path),
            "-filter_complex", f"[1:a]apad,atrim=duration={duration}[a]",
            "-map", "0:v:0", "-map", "[a]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "128k", "-t", str(duration),
            "-movflags", "+faststart", str(voiced_path),
        ]
        audio_process = await asyncio.create_subprocess_exec(
            *audio_command, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, audio_stderr = await audio_process.communicate()
        if audio_process.returncode != 0:
            raise RuntimeError(audio_stderr.decode(errors="replace")[-3000:])

        subtitled_path = work_dir / "subtitled.mp4"
        subtitle_filter_path = str(srt_path.resolve()).replace("\\\\", "/").replace(":", "\\\\:")
        subtitle_command = [
            ffmpeg, "-y", "-i", str(voiced_path),
            "-vf", f"subtitles='{subtitle_filter_path}':force_style='FontName=DejaVu Sans,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=90'",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
            "-c:a", "copy", "-movflags", "+faststart", str(subtitled_path),
        ]
        subtitle_process = await asyncio.create_subprocess_exec(
            *subtitle_command, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, subtitle_stderr = await subtitle_process.communicate()
        if subtitle_process.returncode != 0:
            raise RuntimeError(subtitle_stderr.decode(errors="replace")[-3000:])

        final_path = str(self.output_dir / f"{self.project_id}.mp4")
        exported = await self._call(
            editor.export_video,
            video_path=str(subtitled_path),
            output_path=final_path,
            fps=fps,
        )
        checker = self._dependency("quality", "quality_checker", "VideoQualityChecker")
        quality = checker.check(str(exported), aspect_ratio=aspect_ratio, require_audio=True)
        self.results = {
            "mode": "zero_cost_offline",
            "topic": topic,
            "visual_type": "text-card slides with burned-in captions",
            "audio": "Microsoft Edge Neural TTS en-US-GuyNeural (free, internet required)",
            "captions": str(srt_path),
            "narration": str(voice_path),
            "final_video": str(exported),
            "quality": quality,
        }
        if not quality.get("passed"):
            self.errors = [{"stage": "quality", "error": str(quality.get("failed_checks"))}]
            report_path = self._save_report("failed")
            return {"success": False, "status": "failed", "final_video": str(exported), "quality": quality, "report_path": report_path}
        report_path = self._save_report("completed")
        return {
            "success": True, "status": "completed", "project_id": self.project_id,
            "final_video": str(exported), "report_path": report_path,
            "results": self.results, "errors": []
        }
