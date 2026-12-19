"""Shared Mongo handle — import `client`/`db` from here (server.py, routers).

Se MONGO_URL faltar ou for inválida, o servidor continua de pé: o erro aparece no log e as
rotas que usam o banco respondem 503 com uma mensagem clara, em vez de o app inteiro quebrar.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, IndexModel

load_dotenv(Path(__file__).parent.parent / ".env")

logger = logging.getLogger(__name__)

DB_UNAVAILABLE_DETAIL = "Banco de dados não configurado no servidor (MONGO_URL). Avise o administrador."


class _UnconfiguredDatabase:
    """Stand-in for the Motor database when MONGO_URL is missing: any use raises a 503."""

    def __getattr__(self, name: str):
        raise HTTPException(status_code=503, detail=DB_UNAVAILABLE_DETAIL)

    def __getitem__(self, name: str):
        raise HTTPException(status_code=503, detail=DB_UNAVAILABLE_DETAIL)


def _connect():
    mongo_url = os.environ.get("MONGO_URL", "").strip()
    db_name = os.environ.get("DB_NAME", "").strip() or "clarity"
    if not mongo_url:
        logger.error("MONGO_URL não configurada: rotas que usam o banco vão responder 503.")
        return None, _UnconfiguredDatabase()
    try:
        mongo_client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=10_000)
    except Exception as exc:  # e.g. pymongo InvalidURI — never log the URL itself (it holds the password)
        logger.error("MONGO_URL inválida (%s). Confira o formato mongodb+srv://usuario:senha@host/...", type(exc).__name__)
        return None, _UnconfiguredDatabase()
    return mongo_client, mongo_client[db_name]


client, db = _connect()
db_configured = client is not None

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
    "call_setups": [IndexModel([("user_id", ASCENDING)], name="call_setup_user", unique=True)],
    "feedback": [
        IndexModel([("user_id", ASCENDING), ("analysis_id", ASCENDING)], name="user_analysis_feedback", unique=True),
        IndexModel([("created_at", DESCENDING)], name="feedback_created_desc"),
    ],
    "auth_rate_events": [
        IndexModel([("scope", ASCENDING), ("key_hash", ASCENDING), ("created_at", DESCENDING)], name="auth_rate_window"),
        IndexModel([("expires_at", ASCENDING)], name="auth_rate_expiry", expireAfterSeconds=0),
    ],
}


async def ensure_indexes() -> None:
    if not db_configured:
        return
    for collection, models in INDEXES.items():
        for model in models:  # one at a time so a bad spec skips only itself
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:  # never block boot on an index; the log line names what to fix
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)
