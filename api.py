from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from project_manager import ProjectManager


router = APIRouter(prefix="/api", tags=["Projects"])
project_manager = ProjectManager()


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    topic: str = ""
    settings: dict[str, Any] = Field(default_factory=dict)


class ProductionRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=2000)
    visual_style: str = Field(..., min_length=1, max_length=200)
    country: str = "USA"
    language: str = "English"
    voice_accent: str = "American English"
    aspect_ratio: str = "9:16"
    duration: int = Field(default=60, ge=1, le=3600)
    platform: str = "YouTube Shorts"
    custom_instructions: str = ""


class ProjectUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    topic: str | None = None
    settings: dict[str, Any] | None = None
    status: str | None = None
    progress: int | None = Field(default=None, ge=0, le=100)
    assets: dict[str, Any] | None = None


def _raise_project_error(exc: Exception) -> None:
    if isinstance(exc, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if isinstance(exc, FileNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected project storage error occurred.",
    ) from exc


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_project(request: ProjectCreateRequest):
    try:
        return project_manager.create_project(
            name=request.name,
            description=request.description,
            topic=request.topic,
            settings=request.settings,
        )
    except (ValueError, FileNotFoundError) as exc:
        _raise_project_error(exc)


@router.get("/projects")
def list_projects():
    try:
        return {"projects": project_manager.list_projects()}
    except (ValueError, FileNotFoundError) as exc:
        _raise_project_error(exc)


@router.get("/projects/{project_id}")
def get_project(project_id: str):
    try:
        return project_manager.get_project(project_id)
    except (ValueError, FileNotFoundError) as exc:
        _raise_project_error(exc)


@router.patch("/projects/{project_id}")
def update_project(project_id: str, request: ProjectUpdateRequest):
    try:
        updates = request.model_dump(exclude_unset=True)
        return project_manager.update_project(project_id, updates)
    except (ValueError, FileNotFoundError) as exc:
        _raise_project_error(exc)


@router.delete("/projects/{project_id}")
def delete_project(project_id: str):
    try:
        project_manager.delete_project(project_id)
        return {
            "success": True,
            "project_id": project_id,
            "message": "Project deleted successfully.",
        }
    except (ValueError, FileNotFoundError) as exc:
        _raise_project_error(exc)
        


@router.post("/production/run")
async def run_production(request: ProductionRequest):
    """Start a production run and return its final result or stage error."""
    from production_pipeline import ProductionPipeline

    pipeline = ProductionPipeline()
    result = await pipeline.run_async(
        topic=request.topic,
        visual_style=request.visual_style,
        country=request.country,
        language=request.language,
        voice_accent=request.voice_accent,
        aspect_ratio=request.aspect_ratio,
        duration=request.duration,
        platform=request.platform,
        custom_instructions=request.custom_instructions,
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=result,
        )
    return result
