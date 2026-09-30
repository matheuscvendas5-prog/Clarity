import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pymongo.errors import DuplicateKeyError

from lib.auth import (
    SESSION_COOKIE,
    claim_legacy_data,
    clear_session,
    create_session,
    get_current_user,
    hash_password,
    resolve_current_user,
    verify_password,
)
from lib.db import db
from models.auth import AuthResponse, SessionStatus, UserCreate, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_public(document: dict) -> UserPublic:
    return UserPublic(
        id=document["id"],
        email=document["email"],
        name=document.get("name", ""),
        created_at=document["created_at"],
    )


async def _create_auth_response(document: dict, response: Response) -> AuthResponse:
    await create_session(response, document["id"])
    return AuthResponse(user=_user_public(document))


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(input: UserCreate, response: Response):
    email = str(input.email).strip().lower()
    user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "name": input.name.strip() or email.split("@", 1)[0],
        "password_hash": hash_password(input.password),
        "created_at": datetime.utcnow(),
    }
    try:
        await db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado")

    first_user = await db.users.find().sort("created_at", 1).to_list(1)
    if first_user and first_user[0]["id"] == user["id"]:
        await claim_legacy_data(user["id"])
    return await _create_auth_response(user, response)


@router.post("/login", response_model=AuthResponse)
async def login(input: UserCreate, response: Response):
    email = str(input.email).strip().lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(input.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="E-mail ou senha inválidos")
    first_user = await db.users.find().sort("created_at", 1).to_list(1)
    if first_user and first_user[0]["id"] == user["id"]:
        await claim_legacy_data(user["id"])
    return await _create_auth_response(user, response)


@router.get("/me", response_model=UserPublic)
async def me(current_user: UserPublic = Depends(get_current_user)):
    return current_user


@router.get("/session", response_model=SessionStatus)
async def session_status(request: Request):
    user = await resolve_current_user(request)
    return SessionStatus(authenticated=user is not None, user=user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, response: Response):
    await clear_session(request, response)
    response.status_code = status.HTTP_204_NO_CONTENT