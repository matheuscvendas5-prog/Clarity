from fastapi import APIRouter, Depends

from lib.auth import get_current_user
from lib.dates import today_iso
from lib.db import db
from models.auth import UserPublic
from models.sales import SalesLog, SalesLogCreate

router = APIRouter(prefix="/logs", tags=["sales"])


@router.post("", response_model=SalesLog)
async def create_log(input: SalesLogCreate, current_user: UserPublic = Depends(get_current_user)):
    item = SalesLog(**input.model_dump(), user_id=current_user.id, date=today_iso())
    await db.sales_logs.insert_one(item.model_dump())
    return item


@router.get("", response_model=list[SalesLog])
async def list_logs(current_user: UserPublic = Depends(get_current_user)):
    docs = await db.sales_logs.find({"user_id": current_user.id}).sort("logged_at", -1).to_list(1000)
    return [SalesLog(**doc) for doc in docs]