from datetime import datetime
from bson import ObjectId
from app.database import get_db
from app.auth.password import hash_password, verify_password
from app.schemas.user import UserRegister
from fastapi import HTTPException


def _user_doc_to_dict(doc: dict) -> dict:
    doc["id"] = str(doc["_id"])
    return doc


async def create_user(data: UserRegister) -> dict:
    db = get_db()
    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    doc = {
        "name": data.name,
        "email": data.email,
        "password_hash": hash_password(data.password),
        "created_at": datetime.utcnow(),
    }
    result = await db.users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _user_doc_to_dict(doc)


async def authenticate_user(email: str, password: str) -> dict:
    db = get_db()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return _user_doc_to_dict(user)


async def get_user_by_id(user_id: str) -> dict:
    db = get_db()
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_doc_to_dict(user)


async def change_password(user_id: str, current_password: str, new_password: str):
    db = get_db()
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user or not verify_password(current_password, user["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"password_hash": hash_password(new_password)}},
    )


async def delete_user(user_id: str):
    db = get_db()
    await db.users.delete_one({"_id": ObjectId(user_id)})
    # Also delete all projects owned by user (cascade handled in project service)
