from fastapi import APIRouter

from lib.dates import today_iso
from lib.db import db
from models.sales import SalesLog, SalesLogCreate

router = APIRouter(prefix="/logs", tags=["sales"])


@router.post("", response_model=SalesLog)
async def create_log(input: SalesLogCreate):
    item = SalesLog(**input.model_dump(), date=today_iso())
    await db.sales_logs.insert_one(item.model_dump())
    return item


@router.get("", response_model=list[SalesLog])
async def list_logs():
    docs = await db.sales_logs.find().sort("logged_at", -1).to_list(1000)
    return [SalesLog(**doc) for doc in docs]