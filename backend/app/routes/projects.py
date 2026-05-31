from fastapi import APIRouter, Depends
from app.auth.jwt import get_current_user
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.services.project_service import (
    create_project, list_projects, get_project, update_project, delete_project
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/", response_model=list[ProjectResponse])
async def list_user_projects(current_user: dict = Depends(get_current_user)):
    return await list_projects(current_user["user_id"])


@router.post("/", response_model=ProjectResponse, status_code=201)
async def create_new_project(
    data: ProjectCreate,
    current_user: dict = Depends(get_current_user),
):
    return await create_project(current_user["user_id"], data)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project_detail(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    return await get_project(project_id, current_user["user_id"])


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project_detail(
    project_id: str,
    data: ProjectUpdate,
    current_user: dict = Depends(get_current_user),
):
    return await update_project(project_id, current_user["user_id"], data)


@router.delete("/{project_id}", status_code=204)
async def delete_project_detail(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    await delete_project(project_id, current_user["user_id"])
