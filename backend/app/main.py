import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import connect_db, close_db
from app.routes import auth, projects, integrations, documents, indexing, query, settings

settings_obj = get_settings()

# Ensure upload directory exists
os.makedirs(settings_obj.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings_obj.CHROMA_PERSIST_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="Institutional Memory Agent API",
    description="AI-powered knowledge retrieval for engineering teams",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings_obj.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(integrations.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(indexing.router, prefix="/api/v1")
app.include_router(query.router, prefix="/api/v1")
app.include_router(settings.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "Institutional Memory Agent"}


@app.get("/api/v1/dashboard/{user_id}")
async def dashboard_stats(user_id: str):
    """Returns aggregate dashboard data."""
    from app.database import get_db
    from bson import ObjectId
    from app.auth.jwt import get_current_user
    db = get_db()
    try:
        project_count = await db.projects.count_documents({"user_id": ObjectId(user_id)})
        project_ids = [
            p["_id"] async for p in db.projects.find({"user_id": ObjectId(user_id)}, {"_id": 1})
        ]
        recent_queries = []
        async for q in db.query_history.find(
            {"project_id": {"$in": project_ids}}
        ).sort("created_at", -1).limit(5):
            q["id"] = str(q["_id"])
            q["project_id"] = str(q["project_id"])
            recent_queries.append({
                "id": q["id"],
                "question": q["question"],
                "project_id": q["project_id"],
                "created_at": q["created_at"].isoformat(),
            })
        return {
            "total_projects": project_count,
            "recent_queries": recent_queries,
        }
    except Exception:
        return {"total_projects": 0, "recent_queries": []}
