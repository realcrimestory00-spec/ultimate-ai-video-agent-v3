"""
Ultimate AI Video Agent V3 — Production Pipeline
Gemini-powered orchestration layer.

Coordinates:
1. Script generation
2. Storyboard generation
3. Character consistency
4. Voice generation
5. Video generation
6. Audio mixing
7. Caption generation
8. Video editing and export

Important:
This module orchestrates existing generators. Actual output depends on
the methods, SDK versions, API credentials, and tools available in them.
It never marks an incomplete production as successful.
"""

from __future__ import annotations

import inspect
import json
import logging
import traceback

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional


logger = logging.getLogger(__name__)


class PipelineError(Exception):
    """Raised when a production pipeline stage fails."""


class ProductionPipeline:
    """
    Main orchestration class for AI video production.

    Dependencies are loaded lazily so importing this module does not
    immediately require every optional service to be configured.
    """

    MODULES = {
        "script": ("script_generator", "ScriptGenerator"),
        "storyboard": ("storyboard_generator", "StoryboardGenerator"),
        "character": ("character_consistency", "CharacterConsistency"),
        "voice": ("voice_generator", "VoiceGenerator"),
        "video": ("video_generator", "VideoGenerator"),
        "audio": ("audio_manager", "AudioManager"),
        "captions": ("caption_generator", "CaptionGenerator"),
        "editor": ("video_editor", "VideoEditor"),
        "projects": ("project_manager", "ProjectManager"),
        "seo": ("seo_generator", "SEOGenerator"),
        "quality": ("quality_checker", "QualityChecker"),
    }

    METHOD_ALIASES = {
        "script": (
            "generate_script",
            "create_script",
        ),
        "storyboard": (
            "generate_storyboard",
            "create_storyboard",
        ),
        "character": (
            "create_character_profile",
            "generate_character_profile",
            "build_character_profile",
        ),
        "voice": (
            "generate_voice",
            "generate_speech",
            "create_voice",
        ),
        "video": (
            "generate_video",
            "create_video",
            "generate_scene",
        ),
        "audio": (
            "mix_audio",
            "combine_audio",
            "create_audio_mix",
        ),
        "captions": (
            "generate_captions",
            "create_captions",
            "generate_subtitles",
        ),
        "editor": (
            "export_video",
            "edit_video",
            "create_final_video",
            "assemble_video",
        ),
        "projects": (
            "save_project",
            "create_project",
            "update_project",
        ),
        "seo": (
            "generate_seo",
            "create_seo",
            "generate_metadata",
        ),
        "quality": (
            "check_video",
            "analyze_video",
            "run_quality_check",
        ),
    }

    def __init__(
        self,
        dependencies: Optional[dict[str, Any]] = None,
        output_dir: str = "outputs",
        stop_on_error: bool = True,
    ):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.stop_on_error = stop_on_error
        self.dependencies = dependencies or {}

        self.results: dict[str, Any] = {}
        self.errors: list[dict[str, str]] = []

        self.project_id: Optional[str] = None
        self.started_at: Optional[str] = None

    # ---------------------------------------------------------
    # Dependency loading
    # ---------------------------------------------------------

    def _get_dependency(self, key: str) -> Any:
        """Return an injected dependency or load its module class."""

        if key in self.dependencies:
            return self.dependencies[key]

        if key not in self.MODULES:
            raise PipelineError(
                f"Unknown pipeline dependency: {key}"
            )

        module_name, class_name = self.MODULES[key]

        try:
            import importlib

            module = importlib.import_module(module_name)
            dependency_class = getattr(module, class_name)

            instance = dependency_class()
            self.dependencies[key] = instance

            return instance

        except Exception as exc:
            raise PipelineError(
                f"Could not load {class_name} from "
                f"{module_name}.py: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # Method discovery and safe invocation
    # ---------------------------------------------------------

    def _find_method(
        self,
        dependency: Any,
        stage: str,
    ) -> Callable:
        """Find the first supported method for a pipeline stage."""

        for method_name in self.METHOD_ALIASES.get(stage, ()):
            method = getattr(dependency, method_name, None)

            if callable(method):
                return method

        available = [
            name
            for name in dir(dependency)
            if not name.startswith("_")
            and callable(getattr(dependency, name, None))
        ]

        raise PipelineError(
            f"No supported method found for stage '{stage}'. "
            f"Available public methods: {available}"
        )

    @staticmethod
    def _invoke(
        method: Callable,
        context: dict[str, Any],
    ) -> Any:
        """
        Pass only parameters accepted by the target method.

        This avoids passing unsupported keyword arguments to modules
        with narrower method signatures.
        """

        try:
            signature = inspect.signature(method)
        except (TypeError, ValueError):
            return method(**context)

        parameters = signature.parameters

        accepts_kwargs = any(
            parameter.kind == inspect.Parameter.VAR_KEYWORD
            for parameter in parameters.values()
        )

        if accepts_kwargs:
            return method(**context)

        accepted = {}

        for name, parameter in parameters.items():
            if name in context:
                if parameter.kind == inspect.Parameter.POSITIONAL_ONLY:
                    continue

                accepted[name] = context[name]

        missing = []

        for name, parameter in parameters.items():
            if parameter.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
                inspect.Parameter.POSITIONAL_ONLY,
            ):
                continue

            if (
                parameter.default is inspect.Parameter.empty
                and name not in accepted
            ):
                missing.append(name)

        if missing:
            raise PipelineError(
                "Cannot safely call "
                f"{getattr(method, '__name__', 'unknown method')}. "
                f"Required parameters not available: {missing}"
            )

        return method(**accepted)

    # ---------------------------------------------------------
    # General helpers
    # ---------------------------------------------------------

    @staticmethod
    def _timestamp() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _to_dict(value: Any) -> Any:
        """Convert common result objects into serializable values."""

        if value is None:
            return None

        if isinstance(value, (str, int, float, bool, list, dict)):
            return value

        if isinstance(value, Path):
            return str(value)

        if hasattr(value, "model_dump"):
            return value.model_dump()

        if hasattr(value, "dict") and callable(value.dict):
            return value.dict()

        if hasattr(value, "__dict__"):
            return {
                key: ProductionPipeline._to_dict(item)
                for key, item in vars(value).items()
                if not key.startswith("_")
            }

        return str(value)

    @staticmethod
    def _extract_text(value: Any) -> str:
        """Extract useful text from common generator response formats."""

        if isinstance(value, str):
            return value

        if isinstance(value, dict):
            for key in (
                "text",
                "script",
                "content",
                "transcript",
                "narration",
            ):
                if value.get(key):
                    return str(value[key])

        return str(value)

    def _run_stage(
        self,
        stage: str,
        context: dict[str, Any],
        required: bool = True,
    ) -> Any:
        """Execute a stage and record its result or failure."""

        try:
            dependency = self._get_dependency(stage)
            method = self._find_method(dependency, stage)

            result = self._invoke(method, context)

            if result is None and required:
                raise PipelineError(
                    f"Stage '{stage}' returned no result."
                )

            self.results[stage] = result

            logger.info("Pipeline stage completed: %s", stage)

            return result

        except Exception as exc:
            error = {
                "stage": stage,
                "error": str(exc),
                "timestamp": self._timestamp(),
            }

            self.errors.append(error)

            logger.exception(
                "Pipeline stage failed: %s",
                stage,
            )

            if self.stop_on_error and required:
                raise PipelineError(
                    f"Production stopped at stage '{stage}': {exc}"
                ) from exc

            return None

    def _save_report(self) -> str:
        """Save the pipeline execution report as JSON."""

        report = {
            "project_id": self.project_id,
            "started_at": self.started_at,
            "completed_at": self._timestamp(),
            "status": (
                "completed"
                if not self.errors
                else "failed_or_incomplete"
            ),
            "results": {
                key: self._to_dict(value)
                for key, value in self.results.items()
            },
            "errors": self.errors,
        }

        report_path = (
            self.output_dir
            / f"{self.project_id or 'production'}_report.json"
        )

        report_path.write_text(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
                default=str,
            ),
            encoding="utf-8",
        )

        return str(report_path)

    # ---------------------------------------------------------
    # Main production workflow
    # ---------------------------------------------------------

    def run(
        self,
        topic: Optional[str] = None,
        reference_video_path: Optional[str] = None,
        project_id: Optional[str] = None,
        country: str = "USA",
        language: str = "English",
        voice_accent: str = "American",
        visual_style: Optional[str] = None,
        aspect_ratio: str = "9:16",
        duration: int = 60,
        platform: str = "YouTube Shorts",
        custom_instructions: str = "",
        generate_seo: bool = True,
        run_quality_check: bool = True,
        extra_options: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """
        Run the AI video production workflow.

        Provide either:
        - topic
        - reference_video_path

        A visual style must be explicitly selected.
        """

        if not topic and not reference_video_path:
            raise ValueError(
                "Provide a topic or a reference video path."
            )

        if topic and reference_video_path:
            raise ValueError(
                "Choose one starting mode: topic research "
                "or reference video analysis."
            )

        if not visual_style:
            raise ValueError(
                "A visual style must be selected before production."
            )

        if duration <= 0:
            raise ValueError("Duration must be greater than zero.")

        self.project_id = (
            project_id
            or f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )

        self.started_at = self._timestamp()
        self.results = {}
        self.errors = []

        context = {
            "project_id": self.project_id,
            "topic": topic,
            "reference_video_path": reference_video_path,
            "video_path": reference_video_path,
            "input_video": reference_video_path,
            "country": country,
            "target_country": country,
            "language": language,
            "voice_accent": voice_accent,
            "accent": voice_accent,
            "visual_style": visual_style,
            "style": visual_style,
            "aspect_ratio": aspect_ratio,
            "duration": duration,
            "duration_seconds": duration,
            "platform": platform,
            "custom_instructions": custom_instructions,
            "extra_options": extra_options or {},
            "output_dir": str(self.output_dir),
        }

        try:
            # STEP 1 — Reference analysis or topic-based script
            if reference_video_path:
                context["reference_video_path"] = str(
                    Path(reference_video_path)
                )

                analyzer_module = importlib_module = None

                try:
                    import importlib

                    analyzer_module = importlib.import_module(
                        "reference_video_analyzer"
                    )

                    analyzer_class = getattr(
                        analyzer_module,
                        "ReferenceVideoAnalyzer",
                    )

                    analyzer = analyzer_class()

                    analysis_method = None

                    for name in (
                        "analyze_reference_video",
                        "analyze_video",
                        "analyze",
                    ):
                        candidate = getattr(analyzer, name, None)

                        if callable(candidate):
                            analysis_method = candidate
                            break

                    if analysis_method is None:
                        raise PipelineError(
                            "ReferenceVideoAnalyzer has no supported "
                            "analysis method."
                        )

                    analysis_context = dict(context)

                    analysis = self._invoke(
                        analysis_method,
                        analysis_context,
                    )

                    if analysis is None:
                        raise PipelineError(
                            "Reference video analysis returned no result."
                        )

                    self.results["reference_analysis"] = analysis
                    context["reference_analysis"] = analysis
                    context["analysis"] = analysis
                    context["topic"] = (
                        topic or "Original video based on reference analysis"
                    )

                except Exception as exc:
                    raise PipelineError(
                        f"Reference video analysis failed: {exc}"
                    ) from exc

            # STEP 2 — Script
            script_result = self._run_stage(
                "script",
                context,
            )

            context["script"] = script_result
            context["script_data"] = script_result
            context["script_text"] = self._extract_text(script_result)

            # STEP 3 — Storyboard
            storyboard_result = self._run_stage(
                "storyboard",
                context,
            )

            context["storyboard"] = storyboard_result
            context["scenes"] = storyboard_result

            # STEP 4 — Character consistency
            character_result = self._run_stage(
                "character",
                context,
                required=False,
            )

            if character_result is not None:
                context["character_profile"] = character_result
                context["character"] = character_result

            # STEP 5 — Voice generation
            voice_result = self._run_stage(
                "voice",
                context,
            )

            context["voice"] = voice_result
            context["voice_result"] = voice_result

            # STEP 6 — Video generation
            video_result = self._run_stage(
                "video",
                context,
            )

            context["video"] = video_result
            context["video_result"] = video_result

            # STEP 7 — Audio mixing
            audio_result = self._run_stage(
                "audio",
                context,
                required=False,
            )

            if audio_result is not None:
                context["audio"] = audio_result
                context["audio_result"] = audio_result

            # STEP 8 — Captions and subtitles
            caption_result = self._run_stage(
                "captions",
                context,
                required=False,
            )

            if caption_result is not None:
                context["captions"] = caption_result
                context["subtitle_result"] = caption_result

            # STEP 9 — Final video editing and export
            final_video = self._run_stage(
                "editor",
                context,
            )

            context["final_video"] = final_video
            context["export_result"] = final_video

            # STEP 10 — SEO metadata
            if generate_seo:
                seo_result = self._run_stage(
                    "seo",
                    context,
                    required=False,
                )

                if seo_result is not None:
                    context["seo"] = seo_result

            # STEP 11 — Final quality check
            if run_quality_check:
                quality_result = self._run_stage(
                    "quality",
                    context,
                    required=False,
                )

                if quality_result is not None:
                    context["quality_report"] = quality_result

            report_path = self._save_report()

            return {
                "success": not self.errors,
                "project_id": self.project_id,
                "status": (
                    "completed"
                    if not self.errors
                    else "completed_with_warnings"
                ),
                "final_video": self._to_dict(final_video),
                "report_path": report_path,
                "results": {
                    key: self._to_dict(value)
                    for key, value in self.results.items()
                },
                "errors": self.errors,
            }

        except Exception as exc:
            self.errors.append({
                "stage": "pipeline",
                "error": str(exc),
                "timestamp": self._timestamp(),
            })

            report_path = self._save_report()

            return {
                "success": False,
                "project_id": self.project_id,
                "status": "failed",
                "error": str(exc),
                "report_path": report_path,
                "completed_stages": list(self.results.keys()),
              
