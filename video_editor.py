
"""
Ultimate AI Video Agent V3
Professional FFmpeg Video Editing Engine.
"""

import asyncio
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


class VideoEditor:
    """Edit, combine and export AI-generated video scenes."""

    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.ffmpeg = shutil.which("ffmpeg")
        self.ffprobe = shutil.which("ffprobe")

    def _check_ffmpeg(self):
        if not self.ffmpeg:
            raise RuntimeError(
                "FFmpeg is not installed or not available in PATH."
            )

    async def _run(self, command: list[str]):
        """Run FFmpeg asynchronously."""

        self._check_ffmpeg()

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(
                stderr.decode(errors="replace")[-4000:]
            )

        return stdout.decode(errors="replace")

    async def get_video_info(self, video_path: str) -> dict:
        """Read video metadata using FFprobe."""

        if not self.ffprobe:
            raise RuntimeError("FFprobe is not installed.")

        path = Path(video_path)

        if not path.exists():
            raise FileNotFoundError(video_path)

        command = [
            self.ffprobe,
            "-v", "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,width,height,r_frame_rate",
            "-of", "json",
            str(path),
        ]

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(stderr.decode(errors="replace"))

        return json.loads(stdout.decode())

    async def concatenate_scenes(
        self,
        scene_paths: list[str],
        output_path: Optional[str] = None,
    ) -> str:
        """Join video scenes in the supplied order."""

        if not scene_paths:
            raise ValueError("At least one scene is required.")

        for scene in scene_paths:
            if not Path(scene).is_file():
                raise FileNotFoundError(scene)

        output = Path(
            output_path or self.output_dir / "combined_video.mp4"
        )

        output.parent.mkdir(parents=True, exist_ok=True)

        lines = []

        for scene in scene_paths:
            safe_path = str(Path(scene).resolve()).replace("'", "'\\''")
            lines.append(f"file '{safe_path}'")

        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".txt",
            prefix="ffmpeg_concat_", dir=output.parent, delete=False
        ) as handle:
            handle.write("\n".join(lines))
            list_file = Path(handle.name)

        command = [
            self.ffmpeg,
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_file),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output),
        ]

        try:
            await self._run(command)
        finally:
            list_file.unlink(missing_ok=True)

        return str(output)

    async def add_audio(
        self,
        video_path: str,
        audio_path: str,
        output_path: Optional[str] = None,
        audio_volume: float = 1.0,
    ) -> str:
        """Add or replace the video's audio track."""

        if not 0 <= audio_volume <= 2:
            raise ValueError("Audio volume must be between 0 and 2.")

        if not Path(video_path).is_file():
            raise FileNotFoundError(video_path)

        if not Path(audio_path).is_file():
            raise FileNotFoundError(audio_path)

        output = Path(
            output_path or self.output_dir / "video_with_audio.mp4"
        )

        output.parent.mkdir(parents=True, exist_ok=True)

        command = [
            self.ffmpeg,
            "-y",
            "-i", video_path,
            "-i", audio_path,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-af", f"volume={audio_volume}",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(output),
        ]

        await self._run(command)

        return str(output)

    async def add_subtitles(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: Optional[str] = None,
    ) -> str:
        """Burn SRT or ASS subtitles into a video."""

        if not Path(video_path).is_file():
            raise FileNotFoundError(video_path)

        if not Path(subtitle_path).is_file():
            raise FileNotFoundError(subtitle_path)

        output = Path(
            output_path or self.output_dir / "video_with_subtitles.mp4"
        )

        output.parent.mkdir(parents=True, exist_ok=True)

        subtitle = str(Path(subtitle_path).resolve())

        subtitle = (
            subtitle.replace("\\", "\\\\")
            .replace(":", "\\:")
            .replace("'", "\\'")
            .replace(",", "\\,")
            .replace("[", "\\[")
            .replace("]", "\\]")
        )

        command = [
            self.ffmpeg,
            "-y",
            "-i", video_path,
            "-vf", f"subtitles='{subtitle}'",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(output),
        ]

        await self._run(command)

        return str(output)

    async def resize_video(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        aspect_ratio: str = "9:16",
        resolution: str = "1080p",
    ) -> str:
        """Resize and crop video for social media platforms."""

        if not Path(video_path).is_file():
            raise FileNotFoundError(video_path)

        dimensions = {
            "9:16": (1080, 1920),
            "16:9": (1920, 1080),
            "1:1": (1080, 1080),
        }

        if aspect_ratio not in dimensions:
            raise ValueError("Unsupported aspect ratio.")

        if resolution == "4K":
            scale = 2
        elif resolution == "1080p":
            scale = 1
        else:
            raise ValueError("Resolution must be 1080p or 4K.")

        width, height = dimensions[aspect_ratio]
        width *= scale
        height *= scale

        output = Path(
            output_path or self.output_dir / "resized_video.mp4"
        )

        output.parent.mkdir(parents=True, exist_ok=True)

        command = [
            self.ffmpeg,
            "-y",
            "-i", video_path,
            "-vf",
            (
                f"scale={width}:{height}:"
                "force_original_aspect_ratio=increase,"
                f"crop={width}:{height}"
            ),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output),
        ]

        await self._run(command)

        return str(output)

    async def export_video(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        quality: str = "high",
        fps: int = 30,
    ) -> str:
        """Export final MP4 video."""

        if not Path(video_path).is_file():
            raise FileNotFoundError(video_path)

        quality_settings = {
            "high": "18",
            "medium": "23",
            "maximum": "15",
        }

        if quality not in quality_settings:
            raise ValueError("Unsupported export quality.")

        if fps not in (24, 25, 30, 50, 60):
            raise ValueError("Unsupported frame rate.")

        output = Path(
            output_path or self.output_dir / "final_video.mp4"
        )

        output.parent.mkdir(parents=True, exist_ok=True)

        command = [
            self.ffmpeg,
            "-y",
            "-i", video_path,
            "-r", str(fps),
            "-c:v", "libx264",
            "-preset", "slow",
            "-crf", quality_settings[quality],
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            str(output),
        ]

        await self._run(command)

        return str(output)
        
