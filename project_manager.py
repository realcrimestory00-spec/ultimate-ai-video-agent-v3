"""
Ultimate AI Video Agent V3
Project management and project memory.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECTS_DIR = Path("projects")


class ProjectManager:
    """Create, save, load and update video projects."""

    def __init__(self, storage_dir: str | Path = PROJECTS_DIR):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def create_project(
        self,
        topic: str,
        language: str = "English",
        visual_style: str | None = None,
        platform: str = "YouTube",
        aspect_ratio: str = "9:16",
        duration_seconds: int = 60,
        country: str = "USA",
    ) -> dict[str, Any]:
        """Create a new video production project."""

        if not topic.strip():
            raise ValueError("Project topic cannot be empty.")

        project_id = str(uuid.uuid4())

        project = {
            "project_id": project_id,
            "topic": topic,
            "language": language,
            "visual_style": visual_style,
            "platform": platform,
            "aspect_ratio": aspect_ratio,
            "duration_seconds": duration_seconds,
            "country": country,
            "status": "created",
            "script": None,
            "scenes": [],
            "assets": [],
            "created_at": self._timestamp(),
            "updated_at": self._timestamp(),
        }

        self.save_project(project)
        return project

    def save_project(self, project: dict[str, Any]) -> None:
        """Save project data as JSON."""

        project_id = project.get("project_id")

        if not project_id:
            raise ValueError("Project ID is required.")

        project["updated_at"] = self._timestamp()

        file_path = self._project_path(project_id)

        with file_path.open("w", encoding="utf-8") as file:
            json.dump(
                project,
                file,
                indent=4,
                ensure_ascii=False,
            )

    def load_project(self, project_id: str) -> dict[str, Any]:
        """Load a project using its ID."""

        file_path = self._project_path(project_id)

        if not file_path.exists():
            raise FileNotFoundError(
                f"Project not found: {project_id}"
            )

        with file_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def update_project(
        self,
        project_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        """Update selected project fields."""

        project = self.load_project(project_id)

        protected_fields = {
            "project_id",
            "created_at",
        }

        for key, value in updates.items():
            if key not in protected_fields:
                project[key] = value

        self.save_project(project)
        return project

    def list_projects(self) -> list[dict[str, Any]]:
        """Return summaries of saved projects."""

        projects = []

        for file_path in self.storage_dir.glob("*.json"):
            try:
                with file_path.open("r", encoding="utf-8") as file:
                    project = json.load(file)

                projects.append({
                    "project_id": project.get("project_id"),
                    "topic": project.get("topic"),
                    "status": project.get("status"),
                    "created_at": project.get("created_at"),
                    "updated_at": project.get("updated_at"),
                })

            except (OSError, json.JSONDecodeError):
                continue

        return sorted(
            projects,
            key=lambda item: item.get("updated_at") or "",
            reverse=True,
        )

    def delete_project(self, project_id: str) -> bool:
        """Delete a saved project."""

        file_path = self._project_path(project_id)

        if not file_path.exists():
            return False

        file_path.unlink()
        return True

    def _project_path(self, project_id: str) -> Path:
        """Build a safe project file path."""

        safe_id = str(uuid.UUID(project_id))
        return self.storage_dir / f"{safe_id}.json"

    @staticmethod
    def _timestamp() -> str:
        """Return current UTC timestamp."""

        return datetime.now(timezone.utc).isoformat()
        
