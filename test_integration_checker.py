
"""
Automated Tests — Ultimate AI Video Agent V3

Tests the integration checker and basic production pipeline
validation without making paid Gemini or Veo API calls.

Run:
    python -m unittest test_integration_checker -v
"""

import ast
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from integration_checker import IntegrationChecker
from production_pipeline import ProductionPipeline


class TestIntegrationChecker(unittest.TestCase):

    def setUp(self):
        self.checker = IntegrationChecker()

    def test_add_pass_result(self):
        self.checker.add(
            "test",
            "sample",
            "PASS",
            "Test passed.",
            critical=True,
        )

        self.assertEqual(len(self.checker.results), 1)
        self.assertEqual(
            self.checker.results[0]["status"],
            "PASS",
        )

    def test_add_fail_result(self):
        self.checker.add(
            "test",
            "sample",
            "FAIL",
            "Test failed.",
            critical=True,
        )

        self.assertEqual(
            self.checker.results[0]["status"],
            "FAIL",
        )

        self.assertTrue(
            self.checker.results[0]["critical"]
        )

    def test_missing_file_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)

            with patch(
                "integration_checker.ROOT",
                temporary_root,
            ):
                self.checker.check_file(
                    "missing_file.py"
                )

        result = self.checker.results[-1]

        self.assertEqual(result["status"], "FAIL")
        self.assertIn(
            "missing",
            result["details"].lower(),
        )

    def test_existing_file_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)

            (temporary_root / "sample.py").write_text(
                "VALUE = 123",
                encoding="utf-8",
            )

            with patch(
                "integration_checker.ROOT",
                temporary_root,
            ):
                self.checker.check_file("sample.py")

        self.assertEqual(
            self.checker.results[-1]["status"],
            "PASS",
        )

    def test_valid_python_syntax(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)

            (temporary_root / "valid.py").write_text(
                "def hello():\n    return 'hello'\n",
                encoding="utf-8",
            )

            with patch(
                "integration_checker.ROOT",
                temporary_root,
            ):
                self.checker.check_syntax("valid.py")

        self.assertEqual(
            self.checker.results[-1]["status"],
            "PASS",
        )

    def test_invalid_python_syntax(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)

            (temporary_root / "invalid.py").write_text(
                "def hello(\n    return 'hello'\n",
                encoding="utf-8",
            )

            with patch(
                "integration_checker.ROOT",
                temporary_root,
            ):
                self.checker.check_syntax("invalid.py")

        self.assertEqual(
            self.checker.results[-1]["status"],
            "FAIL",
        )

    def test_pipeline_requires_topic_or_reference(self):
        pipeline = ProductionPipeline(
            dependencies={},
            output_dir=tempfile.mkdtemp(),
        )

        with self.assertRaises(ValueError):
            pipeline.run(
                visual_style="Photorealistic Cinematic"
            )

    def test_pipeline_requires_visual_style(self):
        pipeline = ProductionPipeline(
            dependencies={},
            output_dir=tempfile.mkdtemp(),
        )

        with self.assertRaises(ValueError):
            pipeline.run(
                topic="Artificial Intelligence",
            )

    def test_pipeline_rejects_two_starting_modes(self):
        pipeline = ProductionPipeline(
            dependencies={},
            output_dir=tempfile.mkdtemp(),
        )

        with self.assertRaises(ValueError):
            pipeline.run(
                topic="Artificial Intelligence",
                reference_video_path="reference.mp4",
                visual_style="Documentary",
            )

    def test_pipeline_rejects_invalid_duration(self):
        pipeline = ProductionPipeline(
            dependencies={},
            output_dir=tempfile.mkdtemp(),
        )

        with self.assertRaises(ValueError):
            pipeline.run(
                topic="Artificial Intelligence",
                visual_style="Documentary",
                duration=0,
            )

    def test_method_aliases_are_defined(self):
        required_stages = [
            "script",
            "storyboard",
            "character",
            "voice",
            "video",
            "audio",
            "captions",
            "editor",
        ]

        for stage in required_stages:
            with self.subTest(stage=stage):
                self.assertIn(
                    stage,
                    ProductionPipeline.METHOD_ALIASES,
                )

                self.assertTrue(
                    ProductionPipeline.METHOD_ALIASES[stage]
                )

    def test_safe_method_invocation(self):
        class Example:
            def generate(self, topic, language="English"):
                return {
                    "topic": topic,
                    "language": language,
                }

        result = ProductionPipeline._invoke(
            Example().generate,
            {
                "topic": "AI",
                "language": "Hindi",
                "unused_parameter": "ignored",
            },
        )

        self.assertEqual(result["topic"], "AI")
        self.assertEqual(result["language"], "Hindi")

    def test_missing_required_method_argument(self):
        class Example:
            def generate(self, topic, country):
                return topic, country

        with self.assertRaises(Exception):
            ProductionPipeline._invoke(
                Example().generate,
                {
                    "topic": "AI",
                },
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
    
