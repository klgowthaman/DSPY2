from datetime import datetime
from fastapi import APIRouter, Depends
from bson import ObjectId
from app.auth.jwt import get_current_user
from app.services.project_service import get_project
from app.dspy_agent.agent import run_query
from app.schemas.document import QueryRequest, QueryResponse, QueryHistoryResponse
from app.database import get_db

router = APIRouter(prefix="/query", tags=["query"])


@router.post("/", response_model=QueryResponse)
async def ask_question(
    data: QueryRequest,
    current_user: dict = Depends(get_current_user),
):
    from fastapi import HTTPException
    # Verify ownership
    await get_project(data.project_id, current_user["user_id"])
    try:
        result = await run_query(data.project_id, data.question)
    except Exception as e:
        error_msg = str(e)
        error_msg_lower = error_msg.lower()
        if "404" in error_msg and "models/" in error_msg:
            detail = f"Model configuration error: {error_msg}. Please verify your Model name in LLM Settings (e.g. use 'models/gemini-2.5-flash' for Gemini, or 'gpt-4o-mini' for OpenAI)."
        elif "denied access" in error_msg_lower or "denied_access" in error_msg_lower or "project has been denied" in error_msg_lower:
            detail = "Google Gemini Access Denied: Your Google Cloud project has been denied access by Google. Please create a new project in Google AI Studio, generate a new API key, and update it in LLM Settings."
        elif "authentication" in error_msg_lower or "invalid_api_key" in error_msg_lower or "api key not valid" in error_msg_lower or "permissiondenied" in error_msg_lower or "permission_denied" in error_msg_lower:
            detail = "Authentication failed. Please verify your API Key in LLM Settings."
        elif "quota" in error_msg_lower or "billing" in error_msg_lower or "resourceexhausted" in error_msg_lower or "429" in error_msg_lower:
            detail = "LLM Provider Quota Exceeded: Please check your API billing/quota status on the provider portal."
        else:
            detail = f"LLM error: {error_msg}"
        raise HTTPException(status_code=400, detail=detail)

    # Persist to history
    db = get_db()
    await db.query_history.insert_one({
        "project_id": ObjectId(data.project_id),
        "question": data.question,
        "answer": result["answer"],
        "citations": result["citations"],
        "confidence": result["confidence"],
        "created_at": datetime.utcnow(),
    })

    return QueryResponse(
        question=data.question,
        answer=result["answer"],
        citations=result["citations"],
        confidence=result["confidence"],
        project_id=data.project_id,
    )


@router.get("/history/{project_id}", response_model=list[QueryHistoryResponse])
async def get_query_history(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    await get_project(project_id, current_user["user_id"])
    db = get_db()
    cursor = db.query_history.find(
        {"project_id": ObjectId(project_id)}
    ).sort("created_at", -1).limit(50)
    results = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        doc["project_id"] = project_id
        results.append(doc)
    return results
