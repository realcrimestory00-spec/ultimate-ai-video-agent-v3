
"""
Ultimate AI Video Agent V3
Caption and subtitle generation engine.
"""

import re
from pathlib import Path
from typing import Any


class CaptionGenerator:
    """Generate timed subtitles and styled video captions."""

    CAPTION_STYLES = {
        "white_yellow": {
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H0000FFFF",
            "outline_color": "&H00000000",
        },
        "white_red": {
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H000000FF",
            "outline_color": "&H00000000",
        },
        "gold_white": {
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H0000D7FF",
            "outline_color": "&H00000000",
        },
        "white": {
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H00FFFFFF",
            "outline_color": "&H00000000",
        },
    }

    def __init__(self):
        self.default_font = "Arial"
        self.default_font_size = 58

    @staticmethod
    def _timestamp_to_srt(seconds: float) -> str:
        """Convert seconds into SRT timestamp format."""

        milliseconds = round(seconds * 1000)

        hours = milliseconds // 3_600_000
        milliseconds %= 3_600_000

        minutes = milliseconds // 60_000
        milliseconds %= 60_000

        secs = milliseconds // 1000
        milliseconds %= 1000

        return (
            f"{hours:02}:"
            f"{minutes:02}:"
            f"{secs:02},"
            f"{milliseconds:03}"
        )

    @staticmethod
    def _timestamp_to_ass(seconds: float) -> str:
        """Convert seconds into ASS timestamp format."""

        centiseconds = round(seconds * 100)

        hours = centiseconds // 360000
        centiseconds %= 360000

        minutes = centiseconds // 6000
        centiseconds %= 6000

        secs = centiseconds // 100
        centiseconds %= 100

        return (
            f"{hours}:{minutes:02}:"
            f"{secs:02}.{centiseconds:02}"
        )

    def create_subtitle_segments(
        self,
        narration: str,
        duration_seconds: float,
        words_per_caption: int = 5,
    ) -> list[dict[str, Any]]:
        """Divide narration into timed caption segments."""

        if not narration.strip():
            raise ValueError("Narration cannot be empty.")

        if duration_seconds <= 0:
            raise ValueError("Duration must be positive.")

        if words_per_caption <= 0:
            raise ValueError("Words per caption must be positive.")

        words = narration.split()

        groups = [
            words[index:index + words_per_caption]
            for index in range(0, len(words), words_per_caption)
        ]

        total_words = len(words)
        segments = []

        current_word = 0

        for index, group in enumerate(groups):
            start = duration_seconds * current_word / total_words
            current_word += len(group)
            end = duration_seconds * current_word / total_words

            segments.append({
                "index": index + 1,
                "start": round(start, 3),
                "end": round(end, 3),
                "text": " ".join(group),
            })

        return segments

    def generate_srt(
        self,
        segments: list[dict[str, Any]],
        output_path: str,
    ) -> str:
        """Export subtitle segments as an SRT file."""

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        entries = []

        for index, segment in enumerate(segments, start=1):
            start = self._timestamp_to_srt(segment["start"])
            end = self._timestamp_to_srt(segment["end"])
            text = segment["text"].strip()

            entries.append(
                f"{index}\n{start} --> {end}\n{text}\n"
            )

        content = "\n".join(entries)
        output.write_text(content, encoding="utf-8-sig")

        return str(output)

    def generate_ass(
        self,
        segments: list[dict[str, Any]],
        output_path: str,
        style_name: str = "white_yellow",
        font_name: str | None = None,
        font_size: int | None = None,
        highlight_words: list[str] | None = None,
    ) -> str:
        """Export styled ASS subtitles for video editing."""

        if style_name not in self.CAPTION_STYLES:
            raise ValueError(f"Unknown caption style: {style_name}")

        style = self.CAPTION_STYLES[style_name]

        font = font_name or self.default_font
        size = font_size or self.default_font_size

        header = f"""[Script Info]
Title: Ultimate AI Video Agent Captions
ScriptType: v4.00+
WrapStyle: 2
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},{style['primary_color']},{style['highlight_color']},{style['outline_color']},&H80000000,1,0,1,3,1,2,70,70,170,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        events = []

        for segment in segments:
            start = self._timestamp_to_ass(segment["start"])
            end = self._timestamp_to_ass(segment["end"])

            text = self._escape_ass_text(segment["text"])

            if highlight_words:
                for word in highlight_words:
                    pattern = re.compile(
                        rf"\b{re.escape(word)}\b",
                        re.IGNORECASE,
                    )

                    replacement = (
                        r"{\c" + style["highlight_color"] + "}"
                        + r"\g<0>"
                        + r"{\c" + style["primary_color"] + "}"
                    )

                    text = pattern.sub(replacement, text)

            events.append(
                f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}"
            )

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        output.write_text(
            header + "\n".join(events) + "\n",
            encoding="utf-8-sig",
        )

        return str(output)

    def generate_captions(
        self,
        narration: str,
        duration_seconds: float,
        output_dir: str = "outputs/captions",
        style_name: str = "white_yellow",
        words_per_caption: int = 5,
    ) -> dict[str, Any]:
        """Generate both SRT and ASS captions and return their paths."""
        segments = self.create_subtitle_segments(
            narration=narration,
            duration_seconds=duration_seconds,
            words_per_caption=words_per_caption,
        )
        directory = Path(output_dir)
        directory.mkdir(parents=True, exist_ok=True)
        srt_path = self.generate_srt(segments, str(directory / "captions.srt"))
        ass_path = self.generate_ass(
            segments, str(directory / "captions.ass"), style_name=style_name
        )
        return {
            "srt_path": srt_path,
            "ass_path": ass_path,
            "segments_count": len(segments),
        }

    @staticmethod
    def _escape_ass_text(text: str) -> str:
        """Escape special ASS subtitle characters."""

        return (
            text.replace("\\", r"\\")
            .replace("{", r"\{")
            .replace("}", r"\}")
            .replace("\n", r"\N")
        )
        
