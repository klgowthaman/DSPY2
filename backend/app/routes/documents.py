from fastapi import APIRouter, Depends, UploadFile, File
from app.auth.jwt import get_current_user
from app.services.project_service import get_project
from app.services.document_service import upload_document, list_documents, delete_document
from app.schemas.document import DocumentResponse

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])


@router.get("/", response_model=list[DocumentResponse])
async def list_project_documents(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    await get_project(project_id, current_user["user_id"])
    return await list_documents(project_id)


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_project_document(
    project_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    await get_project(project_id, current_user["user_id"])
    return await upload_document(project_id, file)


@router.delete("/{doc_id}", status_code=204)
async def delete_project_document(
    project_id: str,
    doc_id: str,
    current_user: dict = Depends(get_current_user),
):
    await get_project(project_id, current_user["user_id"])
    await delete_document(doc_id, project_id)
