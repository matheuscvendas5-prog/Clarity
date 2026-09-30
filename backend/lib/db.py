"""Shared Mongo handle — import `client`/`db` from here (server.py, routers, seed.py)."""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, IndexModel

load_dotenv(Path(__file__).parent.parent / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

logger = logging.getLogger(__name__)

# One entry per collection: every field a route filters, sorts, or dedupes on. Applied by ensure_indexes() at startup.
INDEXES: dict[str, list[IndexModel]] = {
    "status_checks": [IndexModel([("timestamp", DESCENDING)], name="timestamp_desc")],
    "sales_logs": [
        IndexModel([("date", DESCENDING)], name="date_desc"),
        IndexModel([("user_id", ASCENDING), ("date", DESCENDING)], name="user_date_desc"),
    ],
    "tasks": [
        IndexModel([("completed", ASCENDING), ("date", ASCENDING), ("time", ASCENDING)], name="task_schedule"),
        IndexModel([("user_id", ASCENDING), ("completed", ASCENDING), ("date", ASCENDING), ("time", ASCENDING)], name="user_task_schedule"),
    ],
    "users": [
        IndexModel([("id", ASCENDING)], name="user_id", unique=True),
        IndexModel([("email", ASCENDING)], name="user_email", unique=True),
    ],
    "sessions": [
        IndexModel([("token_hash", ASCENDING)], name="session_token", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="session_expiry", expireAfterSeconds=0),
    ],
    "auth_migrations": [IndexModel([("name", ASCENDING)], name="migration_name", unique=True)],
    "auth_migration_backups": [
        IndexModel(
            [("migration_name", ASCENDING), ("collection", ASCENDING), ("document_id", ASCENDING)],
            name="migration_document",
            unique=True,
        )
    ],
    "analyses": [
        IndexModel([("id", ASCENDING)], name="analysis_id", unique=True),
        IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_analysis_history"),
    ],
    "ai_usage": [
        IndexModel([("user_id", ASCENDING), ("created_at", DESCENDING)], name="user_ai_usage"),
        IndexModel([("expires_at", ASCENDING)], name="ai_usage_expiry", expireAfterSeconds=0),
    ],
    "auth_rate_events": [
        IndexModel([("scope", ASCENDING), ("key_hash", ASCENDING), ("created_at", DESCENDING)], name="auth_rate_window"),
        IndexModel([("expires_at", ASCENDING)], name="auth_rate_expiry", expireAfterSeconds=0),
    ],
}


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:  # one at a time so a bad spec skips only itself
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:  # never block boot on an index; the log line names what to fix
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)
