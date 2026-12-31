"""
Ultimate AI Video Agent V3
Audio management and mixing using FFmpeg.
"""

import asyncio
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


class AudioManager:
    """Manage voice, background music and sound effects."""

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self.ffmpeg_path = shutil.which(ffmpeg_path)

        if not self.ffmpeg_path:
            raise RuntimeError(
                "FFmpeg executable not found. Install FFmpeg first."
            )

    @staticmethod
    def validate_audio_file(file_path: str) -> Path:
        """Check whether an audio file exists."""

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Audio file not found: {file_path}"
            )

        if not path.is_file():
            raise ValueError("Audio path must point to a file.")

        return path

    async def get_audio_info(
        self,
        audio_path: str,
    ) -> dict[str, Any]:
        """Read audio metadata through FFprobe."""

        source = self.validate_audio_file(audio_path)

        ffprobe_path = shutil.which("ffprobe")

        if not ffprobe_path:
            raise RuntimeError("FFprobe executable not found.")

        process = await asyncio.create_subprocess_exec(
            ffprobe_path,
            "-v", "error",
            "-show_entries",
            "format=duration,size,format_name",
            "-of", "json",
            str(source),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(stderr.decode(errors="replace"))

        return json.loads(stdout.decode("utf-8"))

    async def mix_audio(
        self,
        voice_path: str,
        output_path: str,
        background_music_path: str | None = None,
        sound_effects: list[dict[str, Any]] | None = None,
        voice_volume: float = 1.0,
        music_volume: float = 0.15,
        music_fade_seconds: float = 2.0,
    ) -> dict[str, Any]:
        """Mix narration, background music and positioned sound effects."""

        voice = self.validate_audio_file(voice_path)
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        if not 0.0 <= voice_volume <= 2.0:
            raise ValueError("Voice volume must be between 0 and 2.")

        if not 0.0 <= music_volume <= 2.0:
            raise ValueError("Music volume must be between 0 and 2.")

        if music_fade_seconds < 0:
            raise ValueError("Fade duration cannot be negative.")

        command = [
            self.ffmpeg_path,
            "-y",
            "-i", str(voice),
        ]

        input_count = 1

        music_index = None

        if background_music_path:
            music = self.validate_audio_file(background_music_path)
            music_index = input_count
            command.extend(["-stream_loop", "-1", "-i", str(music)])
            input_count += 1

        effect_indices = []

        for effect in sound_effects or []:
            effect_path = self.validate_audio_file(effect["path"])
            effect_indices.append({
                "input_index": input_count,
                "delay_ms": max(0, int(effect.get("start_ms", 0))),
                "volume": float(effect.get("volume", 0.5)),
            })
            command.extend(["-i", str(effect_path)])
            input_count += 1

        filters = [
            f"[0:a]volume={voice_volume}[voice]"
        ]

        mix_inputs = ["[voice]"]

        if music_index is not None:
            filters.append(
                f"[{music_index}:a]"
                f"volume={music_volume},"
                f"afade=t=in:d={music_fade_seconds},"
                f"apad[music]"
            )
            mix_inputs.append("[music]")

        for effect in effect_indices:
            index = effect["input_index"]
            delay = effect["delay_ms"]
            volume = effect["volume"]

            if not 0.0 <= volume <= 2.0:
                raise ValueError("Effect volume must be between 0 and 2.")

            filters.append(
                f"[{index}:a]"
                f"volume={volume},"
                f"adelay={delay}|{delay}[effect{index}]"
            )

            mix_inputs.append(f"[effect{index}]")

        filters.append(
            "".join(mix_inputs)
            + f"amix=inputs={len(mix_inputs)}:"
            "duration=first:dropout_transition=2,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[out]"
        )

        command.extend([
            "-filter_complex", ";".join(filters),
            "-map", "[out]",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            str(output),
        ])

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(
                f"Audio mixing failed: {stderr.decode(errors='replace')}"
            )

        if not output.exists() or output.stat().st_size == 0:
            raise RuntimeError("Mixed audio output was not created.")

        return {
            "status": "completed",
            "output_path": str(output),
            "file_size_bytes": output.stat().st_size,
            "audio_format": "AAC",
        }
        
