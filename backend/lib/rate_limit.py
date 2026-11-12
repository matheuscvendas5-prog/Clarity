import hashlib
import os
import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException

from lib.config import groq_model
from lib.db import db


def _hash_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


async def enforce_auth_rate_limit(scope: str, client_key: str) -> None:
    limit = int(os.environ.get("AUTH_RATE_LIMIT_PER_15_MIN", "10"))
    now = datetime.utcnow()
    key_hash = _hash_key(client_key or "unknown")
    recent = await db.auth_rate_events.count_documents(
        {"scope": scope, "key_hash": key_hash, "created_at": {"$gte": now - timedelta(minutes=15)}}
    )
    if recent >= limit:
        raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde alguns minutos.")
    await db.auth_rate_events.insert_one(
        {
            "id": str(uuid.uuid4()),
            "scope": scope,
            "key_hash": key_hash,
            "created_at": now,
            "expires_at": now + timedelta(hours=1),
        }
    )


async def begin_ai_usage(user_id: str, analysis_type: str, input_bytes: int) -> str:
    limit = int(os.environ.get("AI_RATE_LIMIT_PER_HOUR", "20"))
    now = datetime.utcnow()
    recent = await db.ai_usage.count_documents(
        {"user_id": user_id, "created_at": {"$gte": now - timedelta(hours=1)}}
    )
    if recent >= limit:
        raise HTTPException(status_code=429, detail="Limite de análises atingido. Tente novamente em até uma hora.")
    usage_id = str(uuid.uuid4())
    await db.ai_usage.insert_one(
        {
            "id": usage_id,
            "user_id": user_id,
            "analysis_type": analysis_type,
            "model": groq_model(),
            "input_bytes": input_bytes,
            "ai_calls": 1,
            "status": "started",
            "created_at": now,
            "expires_at": now + timedelta(days=90),
        }
    )
    return usage_id


async def finish_ai_usage(usage_id: str, status: str, duration_ms: int, error_kind: str | None = None) -> None:
    """`error_kind` is a short category (e.g. "timeout") — never the error text or any conversation content."""
    fields = {"status": status, "duration_ms": duration_ms, "finished_at": datetime.utcnow()}
    if error_kind:
        fields["error_kind"] = error_kind
    await db.ai_usage.update_one({"id": usage_id}, {"$set": fields})