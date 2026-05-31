from datetime import datetime
from bson import ObjectId
from app.database import get_db
from app.schemas.project import ProjectCreate, ProjectUpdate
from fastapi import HTTPException


def _to_response(doc: dict) -> dict:
    doc["id"] = str(doc["_id"])
    doc["user_id"] = str(doc["user_id"])
    return doc


async def create_project(user_id: str, data: ProjectCreate) -> dict:
    db = get_db()
    doc = {
        "user_id": ObjectId(user_id),
        "project_name": data.project_name,
        "description": data.description,
        "status": "active",
        "created_at": datetime.utcnow(),
        "last_indexed": None,
    }
    result = await db.projects.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _to_response(doc)


async def list_projects(user_id: str) -> list[dict]:
    db = get_db()
    cursor = db.projects.find({"user_id": ObjectId(user_id)}).sort("created_at", -1)
    return [_to_response(doc) async for doc in cursor]


async def get_project(project_id: str, user_id: str) -> dict:
    db = get_db()
    doc = await db.projects.find_one({"_id": ObjectId(project_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Project not found")
    if str(doc["user_id"]) != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return _to_response(doc)


async def update_project(project_id: str, user_id: str, data: ProjectUpdate) -> dict:
    await get_project(project_id, user_id)  # ownership check
    db = get_db()
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    await db.projects.update_one({"_id": ObjectId(project_id)}, {"$set": update_data})
    return await get_project(project_id, user_id)


async def delete_project(project_id: str, user_id: str):
    await get_project(project_id, user_id)  # ownership check
    db = get_db()
    pid = ObjectId(project_id)
    # Cascade delete all related data
    await db.projects.delete_one({"_id": pid})
    await db.integrations.delete_many({"project_id": pid})
    await db.llm_configurations.delete_many({"project_id": pid})
    await db.documents.delete_many({"project_id": pid})
    await db.knowledge_base.delete_many({"project_id": pid})
    await db.query_history.delete_many({"project_id": pid})
