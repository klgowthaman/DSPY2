from fastapi import APIRouter, Depends, BackgroundTasks
from app.auth.jwt import get_current_user
from app.services.project_service import get_project
from app.services.indexing_service import start_indexing, indexing_status

router = APIRouter(prefix="/projects/{project_id}/indexing", tags=["indexing"])


@router.post("/start")
async def trigger_indexing(
    project_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    project = await get_project(project_id, current_user["user_id"])
    status = indexing_status.get(project_id, {})
    if status.get("status") == "running":
        return {"message": "Indexing already in progress", "status": "running"}
    background_tasks.add_task(start_indexing, project_id)
    return {"message": "Indexing started", "status": "running"}


@router.get("/status")
async def get_indexing_status(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    project = await get_project(project_id, current_user["user_id"])
    status = indexing_status.get(project_id, {"status": "idle", "message": "Not started"})
    return {
        "project_id": project_id,
        "last_indexed": project.get("last_indexed"),
        **status,
    }
