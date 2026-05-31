import os
import shutil
from datetime import datetime
from bson import ObjectId
from fastapi import UploadFile, HTTPException
from app.database import get_db
from app.config import get_settings
from app.utils.text_extraction import extract_text

settings = get_settings()


async def upload_document(project_id: str, file: UploadFile) -> dict:
    db = get_db()
    allowed_extensions = {"pdf", "docx", "txt", "md", "markdown"}
    ext = file.filename.lower().split(".")[-1]
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}",
        )

    # Save to disk
    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    os.makedirs(project_dir, exist_ok=True)
    safe_name = f"{ObjectId()}_{file.filename}"
    storage_path = os.path.join(project_dir, safe_name)

    with open(storage_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    doc = {
        "project_id": ObjectId(project_id),
        "filename": file.filename,
        "storage_path": storage_path,
        "created_at": datetime.utcnow(),
    }
    result = await db.documents.insert_one(doc)
    doc["_id"] = result.inserted_id
    doc["id"] = str(doc["_id"])
    doc["project_id"] = project_id
    return doc


async def list_documents(project_id: str) -> list[dict]:
    db = get_db()
    cursor = db.documents.find({"project_id": ObjectId(project_id)}).sort("created_at", -1)
    docs = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        doc["project_id"] = project_id
        docs.append(doc)
    return docs


async def delete_document(doc_id: str, project_id: str):
    db = get_db()
    doc = await db.documents.find_one({
        "_id": ObjectId(doc_id),
        "project_id": ObjectId(project_id),
    })
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    # Remove file from disk
    try:
        os.remove(doc["storage_path"])
    except FileNotFoundError:
        pass
    await db.documents.delete_one({"_id": ObjectId(doc_id)})
