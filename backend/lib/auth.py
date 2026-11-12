import hashlib
import os
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request, Response, status
from passlib.context import CryptContext

from lib.config import role_for_email
from lib.db import db
from models.auth import UserPublic

SESSION_COOKIE = "clarity_session"
DEFAULT_SESSION_MAX_AGE = 7 * 24 * 60 * 60
LAST_SEEN_WRITE_INTERVAL = timedelta(minutes=5)  # at most one "last access" write per user per 5 min
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def utcnow_naive() -> datetime:
    return datetime.utcnow()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def _hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _session_max_age() -> int:
    raw = os.environ.get("SESSION_MAX_AGE_SECONDS", str(DEFAULT_SESSION_MAX_AGE))
    try:
        return max(300, int(raw))
    except ValueError:
        return DEFAULT_SESSION_MAX_AGE


def _cookie_secure(request: Request) -> bool:
    if request.url.hostname in {"localhost", "127.0.0.1", "testserver"}:
        return False
    return os.environ.get("COOKIE_SECURE", "true").lower() == "true"


def public_user(document: dict) -> UserPublic:
    # role always comes from ADMIN_EMAIL (env), never from what is stored: removing an
    # e-mail from the variable revokes admin access immediately.
    return UserPublic(
        id=document["id"],
        email=document["email"],
        name=document.get("name", ""),
        created_at=document["created_at"],
        role=role_for_email(document["email"]),
        share_analyses_with_admin=bool(document.get("share_analyses_with_admin", False)),
    )


async def _touch_user(document: dict) -> None:
    """Keeps `last_seen_at` (throttled) and the stored `role` in sync. Best effort."""
    now = utcnow_naive()
    changes: dict = {}
    last_seen = document.get("last_seen_at")
    if not last_seen or now - last_seen >= LAST_SEEN_WRITE_INTERVAL:
        changes["last_seen_at"] = now
    role = role_for_email(document["email"])
    if document.get("role") != role:
        changes["role"] = role
    if changes:
        await db.users.update_one({"id": document["id"]}, {"$set": changes})


async def create_session(request: Request, response: Response, user_id: str) -> None:
    token = secrets.token_urlsafe(32)
    max_age = _session_max_age()
    await db.sessions.insert_one(
        {
            "token_hash": _hash_session_token(token),
            "user_id": user_id,
            "created_at": utcnow_naive(),
            "expires_at": utcnow_naive() + timedelta(seconds=max_age),
        }
    )
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=_cookie_secure(request),
        path="/",
    )


async def clear_session(request: Request, response: Response) -> None:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        await db.sessions.delete_one({"token_hash": _hash_session_token(token)})
    response.delete_cookie(key=SESSION_COOKIE, path="/")


async def resolve_current_user(request: Request) -> UserPublic | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None

    session = await db.sessions.find_one(
        {"token_hash": _hash_session_token(token), "expires_at": {"$gt": utcnow_naive()}}
    )
    if not session:
        return None

    user = await db.users.find_one({"id": session["user_id"]})
    if not user:
        return None
    await _touch_user(user)
    return public_user(user)


async def get_current_user(request: Request) -> UserPublic:
    user = await resolve_current_user(request)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Autenticação necessária")
    return user


async def require_admin(request: Request) -> UserPublic:
    """Backend gate for every /api/admin route: 401 without session, 403 for regular users."""
    user = await get_current_user(request)
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso restrito ao administrador")
    return user


async def claim_legacy_data(user_id: str) -> None:
    """Idempotently assigns only legacy documents without user_id to the first user."""
    migration_name = "assign_legacy_sales_and_tasks_to_first_user"
    marker = await db.auth_migrations.find_one({"name": migration_name})
    if marker and marker.get("status") == "completed":
        return

    if marker and marker.get("user_id") != user_id:
        return

    if not marker:
        try:
            await db.auth_migrations.insert_one(
                {
                    "name": migration_name,
                    "user_id": user_id,
                    "status": "running",
                    "started_at": utcnow_naive(),
                }
            )
        except Exception:
            marker = await db.auth_migrations.find_one({"name": migration_name})
            if not marker or marker.get("user_id") != user_id:
                return

    await db.auth_migrations.update_one(
        {"name": migration_name, "user_id": user_id}, {"$set": {"status": "running"}}
    )
    legacy_filter = {"$or": [{"user_id": {"$exists": False}}, {"user_id": None}]}
    for collection_name in ("sales_logs", "tasks"):
        legacy_documents = await db[collection_name].find(legacy_filter).to_list(None)
        if legacy_documents:
            backups = [
                {
                    "migration_name": migration_name,
                    "collection": collection_name,
                    "document_id": str(document.get("_id")),
                    "document": document,
                    "backed_up_at": utcnow_naive(),
                }
                for document in legacy_documents
            ]
            await db.auth_migration_backups.insert_many(backups, ordered=False)
    await db.sales_logs.update_many(legacy_filter, {"$set": {"user_id": user_id}})
    await db.tasks.update_many(legacy_filter, {"$set": {"user_id": user_id}})
    await db.auth_migrations.update_one(
        {"name": migration_name, "user_id": user_id},
        {"$set": {"status": "completed", "completed_at": utcnow_naive()}},
    )


CurrentUser = UserPublic
get_user = Depends(get_current_user)