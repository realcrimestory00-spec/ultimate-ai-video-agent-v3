import json
import os
import shutil
import subprocess
from typing import Any, Dict, Optional


class VideoQualityChecker:
    """
    Technical quality checker for generated video files.

    Checks:
    - File existence and size
    - Video codec
    - Resolution
    - Frame rate
    - Duration
    - Audio stream
    - Basic export requirements
    """

    def __init__(
        self,
        min_width: int = 720,
        min_height: int = 1280,
        min_duration: float = 1.0,
        max_duration: Optional[float] = None,
        min_fps: float = 24.0,
        max_file_size_mb: Optional[float] = None,
    ):
        self.min_width = min_width
        self.min_height = min_height
        self.min_duration = min_duration
        self.max_duration = max_duration
        self.min_fps = min_fps
        self.max_file_size_mb = max_file_size_mb

    def _run_ffprobe(self, video_path: str) -> Dict[str, Any]:
        if not shutil.which("ffprobe"):
            raise RuntimeError(
                "FFprobe is not installed or not available in PATH."
            )

        command = [
            "ffprobe",
            "-v", "error",
            "-show_entries",
            "format=duration,size,format_name:"
            "stream=codec_type,codec_name,width,height,"
            "r_frame_rate,avg_frame_rate,sample_rate,channels",
            "-of", "json",
            video_path,
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip() or "FFprobe inspection failed."
            )

        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Invalid FFprobe response.") from exc

    @staticmethod
    def _parse_frame_rate(value: Optional[str]) -> float:
        if not value or value == "0/0":
            return 0.0

        try:
            if "/" in value:
                numerator, denominator = value.split("/", 1)
                denominator = float(denominator)

                if denominator == 0:
                    return 0.0

                return float(numerator) / denominator

            return float(value)

        except (ValueError, ZeroDivisionError):
            return 0.0

    def inspect(self, video_path: str) -> Dict[str, Any]:
        if not os.path.isfile(video_path):
            raise FileNotFoundError(
                f"Video file not found: {video_path}"
            )

        if os.path.getsize(video_path) == 0:
            raise ValueError("Video file is empty.")

        data = self._run_ffprobe(video_path)

        streams = data.get("streams", [])
        format_data = data.get("format", {})

        video_stream = next(
            (
                stream for stream in streams
                if stream.get("codec_type") == "video"
            ),
            None,
        )

        audio_stream = next(
            (
                stream for stream in streams
                if stream.get("codec_type") == "audio"
            ),
            None,
        )

        if video_stream is None:
            raise ValueError("No video stream found.")

        duration = float(format_data.get("duration", 0) or 0)
        file_size = os.path.getsize(video_path)
        file_size_mb = file_size / (1024 * 1024)

        frame_rate = self._parse_frame_rate(
            video_stream.get("avg_frame_rate")
            or video_stream.get("r_frame_rate")
        )

        return {
            "file_path": os.path.abspath(video_path),
            "file_name": os.path.basename(video_path),
            "file_size_bytes": file_size,
            "file_size_mb": round(file_size_mb, 2),
            "duration_seconds": round(duration, 2),
            "width": int(video_stream.get("width", 0) or 0),
            "height": int(video_stream.get("height", 0) or 0),
            "fps": round(frame_rate, 2),
            "video_codec": video_stream.get("codec_name"),
            "audio_present": audio_stream is not None,
            "audio_codec": (
                audio_stream.get("codec_name")
                if audio_stream else None
            ),
            "audio_sample_rate": (
                audio_stream.get("sample_rate")
                if audio_stream else None
            ),
            "audio_channels": (
                audio_stream.get("channels")
                if audio_stream else None
            ),
            "format": format_data.get("format_name"),
        }

    def check(
        self,
        video_path: str,
        aspect_ratio: Optional[str] = None,
        require_audio: bool = True,
    ) -> Dict[str, Any]:

        report = self.inspect(video_path)
        checks = {}

        width = report["width"]
        height = report["height"]
        duration = report["duration_seconds"]
        fps = report["fps"]

        checks["video_exists"] = True
        min_width, min_height = self.min_width, self.min_height
        if aspect_ratio == "16:9":
            min_width, min_height = max(self.min_width, 1280), min(self.min_height, 720)
        elif aspect_ratio == "1:1":
            min_width = min_height = min(self.min_width, self.min_height)

        checks["valid_resolution"] = (
            width >= min_width
            and height >= min_height
        )
        checks["valid_duration"] = (
            duration >= self.min_duration
            and (
                self.max_duration is None
                or duration <= self.max_duration
            )
        )
        checks["valid_fps"] = fps >= self.min_fps
        checks["audio_present"] = (
            report["audio_present"] or not require_audio
        )

        checks["file_size_valid"] = (
            self.max_file_size_mb is None
            or report["file_size_mb"] <= self.max_file_size_mb
        )

        if aspect_ratio:
            try:
                expected_width, expected_height = map(
                    int, aspect_ratio.split(":")
                )

                actual_ratio = width / height
                expected_ratio = expected_width / expected_height

                checks["aspect_ratio_valid"] = (
                    abs(actual_ratio - expected_ratio) <= 0.03
                )

            except (ValueError, ZeroDivisionError):
                checks["aspect_ratio_valid"] = False

        errors = [
            name for name, passed in checks.items()
            if not passed
        ]

        report["checks"] = checks
        report["passed"] = len(errors) == 0
        report["failed_checks"] = errors

        report["quality_status"] = (
            "PASS" if report["passed"] else "FAIL"
        )

        return report

    def save_report(
        self,
        report: Dict[str, Any],
        output_path: str,
    ) -> str:

        directory = os.path.dirname(output_path)

        if directory:
            os.makedirs(directory, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return output_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Check generated video quality."
    )

    parser.add_argument("video", help="Path to video file")
    parser.add_argument(
        "--aspect",
        default=None,
        help="Expected aspect ratio, e.g. 9:16 or 16:9",
    )
    parser.add_argument(
        "--no-audio-required",
        action="store_true",
        help="Allow videos without an audio stream",
    )
    parser.add_argument(
        "--report",
        default="quality_report.json",
        help="Output JSON report path",
    )

    args = parser.parse_args()

    checker = VideoQualityChecker()

    try:
        result = checker.check(
            args.video,
            aspect_ratio=args.aspect,
            require_audio=not args.no_audio_required,
        )

        checker.save_report(result, args.report)

        print(json.dumps(result, indent=4))
        print("\nQuality:", result["quality_status"])
        print("Report saved:", args.report)

    except Exception as error:
        print("Quality check failed:", str(error))
        raise SystemExit(1)
        


# Backwards-compatible public class name.
QualityChecker = VideoQualityChecker
