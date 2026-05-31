from motor.motor_asyncio import AsyncIOMotorClient
from app.config import get_settings

settings = get_settings()

client: AsyncIOMotorClient = None
db = None


async def connect_db():
    global client, db
    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.DB_NAME]
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.projects.create_index("user_id")
    await db.integrations.create_index("project_id", unique=True)
    await db.llm_configurations.create_index("project_id", unique=True)
    await db.documents.create_index("project_id")
    await db.knowledge_base.create_index("project_id")
    await db.query_history.create_index("project_id")
    print("✅ Connected to MongoDB")


async def close_db():
    global client
    if client:
        client.close()
        print("❌ MongoDB connection closed")


def get_db():
    return db
