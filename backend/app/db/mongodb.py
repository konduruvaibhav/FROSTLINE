"""MongoDB async connection manager and index initialization."""

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class MongoManager:
    """Manages the Motor MongoDB client and database handle."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


mongo_manager = MongoManager()


async def connect_to_mongo() -> None:
    """Initialize MongoDB connection and ensure indexes."""
    settings = get_settings()
    mongo_manager.client = AsyncIOMotorClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=5000,
    )
    mongo_manager.db = mongo_manager.client[settings.mongodb_db_name]
    try:
        await mongo_manager.client.admin.command("ping")
        await ensure_indexes(mongo_manager.db)
        logger.info("Connected to MongoDB database '%s'", settings.mongodb_db_name)
    except Exception as exc:
        logger.warning("MongoDB ping/index initialization failed: %s", exc)


async def close_mongo_connection() -> None:
    """Close the MongoDB client connection."""
    if mongo_manager.client is not None:
        mongo_manager.client.close()
        mongo_manager.client = None
        mongo_manager.db = None
        logger.info("Closed MongoDB connection")


def get_database() -> AsyncIOMotorDatabase:
    """Return active database handle or raise if uninitialized."""
    if mongo_manager.db is None:
        raise RuntimeError("Database connection is not initialized")
    return mongo_manager.db


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create indexes for frequently queried collections."""
    await db.users.create_index([("email", ASCENDING)], unique=True)
    await db.users.create_index([("organization_id", ASCENDING)])

    await db.equipment.create_index(
        [("organization_id", ASCENDING), ("equipment_id", ASCENDING)],
        unique=True,
    )
    await db.equipment.create_index([("category", ASCENDING)])
    await db.equipment.create_index([("status", ASCENDING)])

    await db.incidents.create_index(
        [("organization_id", ASCENDING), ("incident_id", ASCENDING)],
        unique=True,
    )
    await db.incidents.create_index(
        [("organization_id", ASCENDING), ("equipment_id", ASCENDING)]
    )
    await db.incidents.create_index([("status", ASCENDING)])
    await db.incidents.create_index([("reported_at", DESCENDING)])

    await db.memory_audit_logs.create_index(
        [("organization_id", ASCENDING), ("timestamp", DESCENDING)]
    )
    await db.memory_audit_logs.create_index(
        [("organization_id", ASCENDING), ("equipment_id", ASCENDING)]
    )

    await db.learning_loops.create_index(
        [("organization_id", ASCENDING), ("incident_id", ASCENDING)]
    )
    await db.agent_sessions.create_index(
        [("organization_id", ASCENDING), ("user_id", ASCENDING), ("updated_at", DESCENDING)]
    )
