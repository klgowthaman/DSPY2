from fastapi import APIRouter, Depends
from app.auth.jwt import get_current_user
from app.schemas.user import ChangePassword
from app.services.user_service import change_password, delete_user
from app.database import get_db
from bson import ObjectId

router = APIRouter(prefix="/settings", tags=["settings"])


@router.put("/change-password", status_code=200)
async def update_password(
    data: ChangePassword,
    current_user: dict = Depends(get_current_user),
):
    await change_password(
        current_user["user_id"],
        data.current_password,
        data.new_password,
    )
    return {"message": "Password updated successfully"}


@router.delete("/account", status_code=200)
async def delete_account(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    db = get_db()
    # Cascade: delete all user projects and related data
    async for project in db.projects.find({"user_id": ObjectId(user_id)}):
        pid = project["_id"]
        await db.integrations.delete_many({"project_id": pid})
        await db.llm_configurations.delete_many({"project_id": pid})
        await db.documents.delete_many({"project_id": pid})
        await db.knowledge_base.delete_many({"project_id": pid})
        await db.query_history.delete_many({"project_id": pid})
    await db.projects.delete_many({"user_id": ObjectId(user_id)})
    await delete_user(user_id)
    return {"message": "Account deleted successfully"}
