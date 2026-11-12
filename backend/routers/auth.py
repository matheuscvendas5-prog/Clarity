import os
import secrets
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pymongo.errors import DuplicateKeyError

from lib.auth import (
    SESSION_COOKIE,
    apply_admin_reset,
    end_user_sessions,
    get_session_user,
    claim_legacy_data,
    clear_session,
    create_session,
    get_current_user,
    hash_password,
    public_user,
    resolve_current_user,
    verify_password,
)
from lib.db import db
from lib.rate_limit import enforce_auth_rate_limit
from lib.config import role_for_email
from models.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    SessionStatus,
    SignupRequest,
    UserPublic,
    UserSettings,
)

router = APIRouter(prefix="/auth", tags=["auth"])


async def _create_auth_response(document: dict, request: Request, response: Response) -> AuthResponse:
    await create_session(request, response, document["id"])
    await db.users.update_one(
        {"id": document["id"]},
        {"$set": {"last_seen_at": datetime.utcnow(), "role": role_for_email(document["email"])}},
    )
    return AuthResponse(user=public_user(document))


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(input: SignupRequest, request: Request, response: Response):
    await enforce_auth_rate_limit("signup", request.client.host if request.client else "unknown")
    expected_code = os.environ.get("PILOT_INVITE_CODE", "")
    if not expected_code or not secrets.compare_digest(input.invite_code, expected_code):
        raise HTTPException(status_code=403, detail="Código de convite inválido")
    if not input.accepted_privacy:
        raise HTTPException(status_code=422, detail="É preciso aceitar a Política de Privacidade para criar a conta")
    email = str(input.email).strip().lower()
    user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "name": input.name.strip() or email.split("@", 1)[0],
        "password_hash": hash_password(input.password),
        "created_at": datetime.utcnow(),
        "role": role_for_email(email),
        "share_analyses_with_admin": False,  # privacy: off until the user turns it on
        "must_change_password": False,
        "privacy_accepted_at": datetime.utcnow(),
    }
    try:
        await db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado")

    first_user = await db.users.find().sort("created_at", 1).to_list(1)
    if first_user and first_user[0]["id"] == user["id"]:
        await claim_legacy_data(user["id"])
    return await _create_auth_response(user, request, response)


@router.post("/login", response_model=AuthResponse)
async def login(input: LoginRequest, request: Request, response: Response):
    await enforce_auth_rate_limit("login", request.client.host if request.client else "unknown")
    await apply_admin_reset()  # emergency ADMIN_RESET_PASSWORD (applied once per value)
    email = str(input.email).strip().lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(input.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="E-mail ou senha inválidos")
    first_user = await db.users.find().sort("created_at", 1).to_list(1)
    if first_user and first_user[0]["id"] == user["id"]:
        await claim_legacy_data(user["id"])
    return await _create_auth_response(user, request, response)


@router.get("/me", response_model=UserPublic)
async def me(current_user: UserPublic = Depends(get_session_user)):
    return current_user


@router.post("/change-password", response_model=AuthResponse)
async def change_password(
    input: ChangePasswordRequest,
    request: Request,
    response: Response,
    current_user: UserPublic = Depends(get_session_user),
):
    """Replaces the password. After a temporary password the current one is not asked again
    (the user just logged in with it); otherwise `current_password` is required."""
    await enforce_auth_rate_limit("change-password", current_user.id)
    user = await db.users.find_one({"id": current_user.id})
    if not user:
        raise HTTPException(status_code=401, detail="Autenticação necessária")
    if not current_user.must_change_password:
        if not input.current_password or not verify_password(input.current_password, user["password_hash"]):
            raise HTTPException(status_code=403, detail="Senha atual incorreta")
    if verify_password(input.new_password, user["password_hash"]):
        raise HTTPException(status_code=422, detail="A nova senha precisa ser diferente da atual")
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"password_hash": hash_password(input.new_password), "must_change_password": False}},
    )
    await end_user_sessions(user["id"])  # every device must log in again; this one gets a fresh session
    user["must_change_password"] = False
    return await _create_auth_response(user, request, response)


@router.get("/settings", response_model=UserSettings)
async def get_settings(current_user: UserPublic = Depends(get_current_user)):
    return UserSettings(share_analyses_with_admin=current_user.share_analyses_with_admin)


@router.patch("/settings", response_model=UserSettings)
async def update_settings(input: UserSettings, current_user: UserPublic = Depends(get_current_user)):
    await db.users.update_one(
        {"id": current_user.id},
        {"$set": {"share_analyses_with_admin": input.share_analyses_with_admin}},
    )
    return input


@router.get("/session", response_model=SessionStatus)
async def session_status(request: Request):
    user = await resolve_current_user(request)
    return SessionStatus(authenticated=user is not None, user=user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, response: Response):
    await clear_session(request, response)
    response.status_code = status.HTTP_204_NO_CONTENT