import importlib.util
import os
import shutil
from typing import Dict, Any


class PreflightCheck:
    """Check whether the system is ready to run."""

    REQUIRED_PACKAGES = [
        "fastapi",
        "uvicorn",
        "pydantic",
        "google.genai",
        "dotenv",
        "httpx",
    ]

    def check_environment(self) -> Dict[str, Any]:
        api_key = os.getenv("GOOGLE_API_KEY")

        return {
            "google_api_key": bool(api_key),
            "ffmpeg": shutil.which("ffmpeg") is not None,
            "ffprobe": shutil.which("ffprobe") is not None,
            "python_packages": self.check_packages(),
        }

    def check_packages(self) -> Dict[str, bool]:
        results = {}

        for package in self.REQUIRED_PACKAGES:
            module_name = package.split(".")[0]
            results[package] = (
                importlib.util.find_spec(module_name) is not None
            )

        return results

    def run(self) -> Dict[str, Any]:
        checks = self.check_environment()

        package_results = checks["python_packages"]

        checks["all_packages_installed"] = all(
            package_results.values()
        )

        checks["ready"] = (
            checks["google_api_key"]
            and checks["ffmpeg"]
            and checks["ffprobe"]
            and checks["all_packages_installed"]
        )

        return checks


if __name__ == "__main__":
    checker = PreflightCheck()
    result = checker.run()

    print("\nULTIMATE AI VIDEO AGENT - SYSTEM CHECK")
    print("=" * 45)

    for name, value in result.items():
        if isinstance(value, dict):
            print(f"\n{name}:")
            for package, installed in value.items():
                print(
                    f"  {package}: "
                    f"{'OK' if installed else 'MISSING'}"
                )
        else:
            print(
                f"{name}: "
                f"{'OK' if value else 'MISSING'}"
            )

    print("\nSystem ready:", result["ready"])
