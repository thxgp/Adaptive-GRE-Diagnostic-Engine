from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import get_settings

settings = get_settings()

client: AsyncIOMotorClient = AsyncIOMotorClient(settings.mongodb_uri)
db: AsyncIOMotorDatabase = client[settings.database_name]

# Collections
questions_collection = db["questions"]
sessions_collection = db["user_sessions"]


async def init_db():
    """Create indexes for optimal query performance."""
    await questions_collection.create_index("difficulty")
    await questions_collection.create_index("topic")
    await questions_collection.create_index([("difficulty", 1), ("topic", 1)])
    await sessions_collection.create_index("session_id", unique=True)
    await sessions_collection.create_index("clerk_user_id")
    # Auto-expire incomplete sessions after 24 hours
    await sessions_collection.create_index(
        "created_at", expireAfterSeconds=86400,
        partialFilterExpression={"is_complete": False},
    )


async def close_db():
    """Close the MongoDB connection."""
    client.close()
