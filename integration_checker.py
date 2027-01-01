"""
Ultimate AI Video Agent V3 — Integration Checker

Checks:
- Required project files
- Python dependencies
- Required classes and methods
- Gemini API key configuration
- FFmpeg and FFprobe
- Python syntax
- Basic project integration readiness

Run:
    python integration_checker.py

Exit codes:
    0 = All critical checks passed
    1 = One or more critical checks failed
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import shutil
import sys

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / "outputs" / "diagnostics"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Project file definitions
# ---------------------------------------------------------

REQUIRED_FILES = [
    "SKILL.md",
    "requirements.txt",
    "config.py",
    ".env.example",
    "main.py",
    "api.py",
    "gemini_client.py",
    "project_manager.py",
    "script_generator.py",
    "storyboard_generator.py",
    "style_engine.py",
    "country_localization.py",
    "video_generator.py",
    "character_consistency.py",
    "voice_generator.py",
    "audio_manager.py",
    "caption_generator.py",
    "video_editor.py",
    "seo_generator.py",
    "thumbnail_generator.py",
    "topic_researcher.py",
    "reference_video_analyzer.py",
    "transcription_manager.py",
    "production_pipeline.py",
    "preflight_check.py",
    "quality_checker.py",
    ".gitignore",
    "README.md",
]

# Critical modules and their expected classes.
EXPECTED_CLASSES = {
    "config.py": ["Settings"],
    "gemini_client.py": ["GeminiClient"],
    "project_manager.py": ["ProjectManager"],
    "script_generator.py": ["ScriptGenerator"],
    "storyboard_generator.py": ["StoryboardGenerator"],
    "character_consistency.py": ["CharacterConsistency"],
    "voice_generator.py": ["VoiceGenerator"],
    "video_generator.py": ["VideoGenerator"],
    "audio_manager.py": ["AudioManager"],
    "caption_generator.py": ["CaptionGenerator"],
    "video_editor.py": ["VideoEditor"],
    "seo_generator.py": ["SEOGenerator"],
    "reference_video_analyzer.py": ["ReferenceVideoAnalyzer"],
    "transcription_manager.py": ["TranscriptionManager"],
    "production_pipeline.py": ["ProductionPipeline"],
    "quality_checker.py": ["QualityChecker"],
}

# At least one listed method should exist for each critical stage.
EXPECTED_METHODS = {
    "script_generator.py": [
        "generate_script",
        "create_script",
    ],
    "storyboard_generator.py": [
        "generate_storyboard",
        "create_storyboard",
    ],
    "character_consistency.py": [
        "create_character_profile",
        "generate_character_profile",
        "build_character_profile",
    ],
    "voice_generator.py": [
        "generate_voice",
        "generate_speech",
        "create_voice",
    ],
    "video_generator.py": [
        "generate_video",
        "create_video",
        "generate_scene",
    ],
    "audio_manager.py": [
        "mix_audio",
        "combine_audio",
        "create_audio_mix",
    ],
    "caption_generator.py": [
        "generate_captions",
        "create_captions",
        "generate_subtitles",
    ],
    "video_editor.py": [
        "export_video",
        "edit_video",
        "create_final_video",
        "assemble_video",
    ],
}

OPTIONAL_FILES = [
    "tests",
    "LICENSE",
    "pyproject.toml",
]


# ---------------------------------------------------------
# Report helpers
# ---------------------------------------------------------

class IntegrationChecker:

    def __init__(self) -> None:
        self.results: list[dict[str, Any]] = []

    def add(
        self,
        category: str,
        name: str,
        status: str,
        details: str = "",
        critical: bool = False,
    ) -> None:
        self.results.append({
            "category": category,
            "name": name,
            "status": status,
            "details": details,
            "critical": critical,
        })

    def check_file(self, filename: str) -> None:
        path = ROOT / filename

        if path.is_file():
            self.add(
                "files",
                filename,
                "PASS",
                "File exists.",
                critical=True,
            )
        else:
            self.add(
                "files",
                filename,
                "FAIL",
                "Required file is missing.",
                critical=True,
            )

    # -----------------------------------------------------
    # Python syntax checks
    # -----------------------------------------------------

    def check_syntax(self, filename: str) -> None:
        path = ROOT / filename

        if not path.is_file():
            return

        try:
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(path))

            self.add(
                "syntax",
                filename,
                "PASS",
                "Python syntax is valid.",
                critical=True,
            )

        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            self.add(
                "syntax",
                filename,
                "FAIL",
                str(exc),
                critical=True,
            )

    # -----------------------------------------------------
    # AST inspection
    # -----------------------------------------------------

    def _parse_module(
        self,
        filename: str,
    ) -> ast.Module | None:

        path = ROOT / filename

        if not path.is_file():
            return None

        try:
            return ast.parse(
                path.read_text(encoding="utf-8"),
                filename=str(path),
            )
        except (SyntaxError, UnicodeDecodeError, OSError):
            return None

    def check_classes(self) -> None:

        for filename, expected_classes in EXPECTED_CLASSES.items():
            tree = self._parse_module(filename)

            if tree is None:
                self.add(
                    "classes",
                    filename,
                    "FAIL",
                    "Cannot inspect module.",
                    critical=True,
                )
                continue

            found = {
                node.name
                for node in ast.walk(tree)
                if isinstance(node, ast.ClassDef)
            }

            missing = [
                name
                for name in expected_classes
                if name not in found
            ]

            if missing:
                self.add(
                    "classes",
                    filename,
                    "FAIL",
                    f"Missing expected classes: {missing}",
                    critical=True,
                )
            else:
                self.add(
                    "classes",
                    filename,
                    "PASS",
                    f"Found: {expected_classes}",
                    critical=True,
                )

    def check_methods(self) -> None:

        for filename, expected_methods in EXPECTED_METHODS.items():
            tree = self._parse_module(filename)

            if tree is None:
                continue

            found = {
                node.name
                for node in ast.walk(tree)
                if isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef),
                )
            }

            matching = [
                name
                for name in expected_methods
                if name in found
            ]

            if matching:
                self.add(
                    "methods",
                    filename,
                    "PASS",
                    f"Found supported method(s): {matching}",
                    critical=True,
                )
            else:
                self.add(
                    "methods",
                    filename,
                    "FAIL",
                    f"No expected method found. Expected one of: "
                    f"{expected_methods}",
                    critical=True,
                )

    # -----------------------------------------------------
    # Python dependency checks
    # -----------------------------------------------------

    def check_package(
        self,
        package_name: str,
        import_name: str | None = None,
        critical: bool = True,
    ) -> None:

        module_name = import_name or package_name

        try:
            available = (
                importlib.util.find_spec(module_name) is not None
            )

            self.add(
                "dependencies",
                package_name,
                "PASS" if available else "FAIL",
                (
                    "Package is available."
                    if available
                    else f"Python module '{module_name}' not found."
                ),
                critical=critical,
            )

        except (ImportError, ModuleNotFoundError, ValueError) as exc:
            self.add(
                "dependencies",
                package_name,
                "FAIL",
                str(exc),
                critical=critical,
            )

    def check_dependencies(self) -> None:

        self.check_package("google-genai", "google.genai")
        self.check_package("fastapi")
        self.check_package("uvicorn")
        self.check_package("pydantic")
        self.check_package("pydantic-settings")
        self.check_package("python-dotenv", "dotenv")
        self.check_package("Pillow", "PIL")
        self.check_package("requests")

    # -----------------------------------------------------
    # External tool checks
    # -----------------------------------------------------

    def check_executable(
        self,
        executable: str,
        critical: bool = True,
    ) -> None:

        path = shutil.which(executable)

        self.add(
            "external_tools",
            executable,
            "PASS" if path else "FAIL",
            (
                f"Found at: {path}"
                if path
                else f"{executable} is not available in PATH."
            ),
            critical=critical,
        )

    # -----------------------------------------------------
    # Environment checks
    # -----------------------------------------------------

    def check_environment(self) -> None:

        api_key = os.getenv("GOOGLE_API_KEY")

        if api_key and api_key.strip():
            self.add(
                "environment",
                "GOOGLE_API_KEY",
                "PASS",
                "API key is configured. Value is not displayed.",
                critical=True,
            )
        else:
            self.add(
                "environment",
                "GOOGLE_API_KEY",
                "FAIL",
                "Set GOOGLE_API_KEY in the runtime environment.",
                critical=True,
            )

        env_example = ROOT / ".env.example"

        if env_example.is_file():
            self.add(
                "environment",
                ".env.example",
                "PASS",
                "Environment template exists.",
                critical=False,
            )

    # -----------------------------------------------------
    # Pipeline integration checks
    # -----------------------------------------------------

    def check_pipeline_references(self) -> None:

        path = ROOT / "production_pipeline.py"

        if not path.is_file():
            return

        try:
            source = path.read_text(encoding="utf-8")

            expected_references = [
                "ScriptGenerator",
                "StoryboardGenerator",
                "CharacterConsistency",
                "VoiceGenerator",
                "VideoGenerator",
                "AudioManager",
                "CaptionGenerator",
                "VideoEditor",
            ]

            missing = [
                name
                for name in expected_references
                if name not in source
            ]

            if missing:
                self.add(
                    "pipeline",
                    "production_pipeline.py",
                    "WARN",
                    f"Expected integration references not found: {missing}",
                    critical=False,
                )
            else:
                self.add(
                    "pipeline",
                    "production_pipeline.py",
                    "PASS",
                    "Expected generator references are present.",
                    critical=False,
                )

        except OSError as exc:
            self.add(
                "pipeline",
                "production_pipeline.py",
                "FAIL",
                str(exc),
                critical=False,
            )

    # -----------------------------------------------------
    # Complete diagnostic run
    # -----------------------------------------------------

    def run(self) -> dict[str, Any]:

        print("\n" + "=" * 60)
        print("ULTIMATE AI VIDEO AGENT V3")
        print("INTEGRATION DIAGNOSTIC")
        print("=" * 60)

        print("\n[1/7] Checking project files...")

        for filename in REQUIRED_FILES:
            self.check_file(filename)

        print("[2/7] Checking Python syntax...")

        for filename in REQUIRED_FILES:
            if filename.endswith(".py"):
                self.check_syntax(filename)

        print("[3/7] Checking expected classes...")
        self.check_classes()

        print("[4/7] Checking generator methods...")
        self.check_methods()

        print("[5/7] Checking dependencies...")
        self.check_dependencies()

        print("[6/7] Checking FFmpeg and environment...")
        self.check_executable("ffmpeg")
        self.check_executable("ffprobe")
        self.check_environment()

        print("[7/7] Checking pipeline references...")
        self.check_pipeline_references()

        failed_critical = [
            item for item in self.results
            if item["status"] == "FAIL" and item["critical"]
        ]

        warnings = [
            item for item in self.results
            if item["status"] in ("WARN", "FAIL")
            and not item["critical"]
        ]

        passed = sum(
            item["status"] == "PASS"
            for item in self.results
        )

        failed = sum(
            item["status"] == "FAIL"
            for item in self.results
        )

        report = {
            "project": "Ultimate AI Video Agent V3",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "python_version": sys.version,
            "project_root": str(ROOT),
            "summary": {
                "total_checks": len(self.results),
                "passed": passed,
                "failed": failed,
                "critical_failures": len(failed_critical),
                "warnings": len(warnings),
                "ready_for_integration_testing": (
                    len(failed_critical) == 0
                ),
            },
            "results": self.results,
        }

        report_path = (
            REPORT_DIR / "integration_report.json"
        )

        report_path.write_text(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        print("\n" + "=" * 60)
        print("DIAGNOSTIC SUMMARY")
        print("=" * 60)

        print(f"Total checks: {len(self.results)}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Critical failures: {len(failed_critical)}")
        print(f"Warnings: {len(warnings)}")

        print("\nDetailed results:")

        for item in self.results:
            print(
                f"[{item['status']}] "
                f"{item['category']} / {item['name']}"
            )

            if item["details"]:
                print(f"    {item['details']}")

        print("\nReport saved to:")
        print(report_path)

        if failed_critical:
            print("\nRESULT: NOT READY")
            print("Fix critical failures before integration testing.")
        else:
            print("\nRESULT: BASIC CHECKS PASSED")
            print(
                "This does not prove that real video generation "
                "or every API integration works."
            )

        return report


# ---------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------

def main() -> int:

    checker = IntegrationChecker()
    report = checker.run()

    if report["summary"]["critical_failures"] > 0:
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    
