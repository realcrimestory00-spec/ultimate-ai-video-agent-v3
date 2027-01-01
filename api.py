from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, Optional

from project_manager import ProjectManager


router = APIRouter(prefix="/api", tags=["AI Video Agent"])

project_manager = ProjectManager()


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str = ""
    settings: Dict[str, Any] = Field(default_factory=dict)


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None


@router.get("/status")
async def api_status():
    return {
        "success": True,
        "service": "Ultimate AI Video Agent V3",
        "status": "online",
        "message": "API is running."
    }


@router.post("/projects")
async def create_project(request: ProjectCreateRequest):
    try:
        project = project_manager.create_project(
            name=request.name,
            description=request.description,
            settings=request.settings,
        )

        return {
            "success": True,
            "project": project,
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@router.get("/projects")
async def list_projects():
    try:
        projects = project_manager.list_projects()

        return {
            "success": True,
            "projects": projects,
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@router.get("/projects/{project_id}")
async def get_project(project_id: str):
    try:
        project = project_manager.load_project(project_id)

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        return {
            "success": True,
            "project": project,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@router.put("/projects/{project_id}")
async def update_project(
    project_id: str,
    request: ProjectUpdateRequest,
):
    try:
        updates = request.model_dump(exclude_unset=True)

        project = project_manager.update_project(
            project_id,
            updates,
        )

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        return {
            "success": True,
            "project": project,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    try:
        result = project_manager.delete_project(project_id)

        if not result:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        return {
            "success": True,
            "message": "Project deleted successfully.",
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )
        
