from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ProjectManager:
    """JSON-based project storage with atomic writes and UUID validation."""

    def __init__(self, projects_dir: str | Path | None = None):
        if projects_dir is None:
            projects_dir = Path(__file__).resolve().parent / "projects"

        self.projects_dir = Path(projects_dir).expanduser().resolve()
        self.projects_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate_id(project_id: str) -> str:
        try:
            return str(uuid.UUID(str(project_id)))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid project ID. A valid UUID is required.") from exc

    def _project_path(self, project_id: str) -> Path:
        safe_id = self._validate_id(project_id)
        path = (self.projects_dir / f"{safe_id}.json").resolve()

        if path.parent != self.projects_dir:
            raise ValueError("Invalid project path.")

        return path

    def _atomic_write(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix=".tmp",
                prefix=f".{path.stem}_",
                dir=str(path.parent),
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)
                json.dump(data, temp_file, ensure_ascii=False, indent=2)
                temp_file.flush()
                os.fsync(temp_file.fileno())

            os.replace(temp_path, path)

        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)

    def save_project(
        self,
        project_id: str | None = None,
        data: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Save a project.

        Supports:
          save_project(data={...})
          save_project(project_id, data)
          save_project(data={...}, project_id=...)
        """
        payload = dict(data or {})

        if project_id is None:
            project_id = payload.get("project_id")

        if project_id is None:
            project_id = str(uuid.uuid4())
        else:
            project_id = self._validate_id(project_id)

        existing = {}
        path = self._project_path(project_id)

        if path.exists():
            existing = self.load_project(project_id)

        now = self._now()
        payload.update(kwargs)
        payload["project_id"] = project_id
        payload["created_at"] = existing.get("created_at", payload.get("created_at", now))
        payload["updated_at"] = now

        self._atomic_write(path, payload)
        return payload

    def create_project(
        self,
        name: str,
        description: str = "",
        settings: dict[str, Any] | None = None,
        topic: str | None = None,
        project_id: str | None = None,
        **extra: Any,
    ) -> dict[str, Any]:
        if not str(name).strip():
            raise ValueError("Project name cannot be empty.")

        data = {
            "name": str(name).strip(),
            "description": description,
            "topic": topic or "",
            "settings": settings or {},
            "status": "created",
            "progress": 0,
            "assets": {},
        }
        data.update(extra)
        return self.save_project(project_id=project_id, data=data)

    def load_project(self, project_id: str) -> dict[str, Any]:
        path = self._project_path(project_id)

        if not path.is_file():
            raise FileNotFoundError(f"Project not found: {project_id}")

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Project file is corrupted: {project_id}") from exc

        if not isinstance(data, dict):
            raise ValueError(f"Invalid project data: {project_id}")

        return data

    def get_project(self, project_id: str) -> dict[str, Any]:
        return self.load_project(project_id)

    def update_project(
        self,
        project_id: str,
        updates: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        project = self.load_project(project_id)
        changes = dict(updates or {})
        changes.update(kwargs)

        # These fields are managed by the storage layer.
        changes.pop("project_id", None)
        changes.pop("created_at", None)
        changes.pop("updated_at", None)

        project.update(changes)
        return self.save_project(project_id=project_id, data=project)

    def list_projects(self) -> list[dict[str, Any]]:
        projects = []

        for path in sorted(self.projects_dir.glob("*.json")):
            try:
                with path.open("r", encoding="utf-8") as file:
                    data = json.load(file)
                if isinstance(data, dict):
                    projects.append(data)
            except (OSError, json.JSONDecodeError):
                # Ignore unreadable project files; diagnostics can report them.
                continue

        projects.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
        return projects

    def delete_project(self, project_id: str) -> bool:
        path = self._project_path(project_id)

        if not path.is_file():
            raise FileNotFoundError(f"Project not found: {project_id}")

        path.unlink()
        return True
        
