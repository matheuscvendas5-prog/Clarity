from fastapi import APIRouter, HTTPException
from pymongo import ReturnDocument

from lib.dates import today_iso
from lib.db import db
from models.sales import Task, TaskCreate, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[Task])
async def list_tasks():
    docs = await db.tasks.find().sort([("completed", 1), ("date", 1), ("time", 1)]).to_list(1000)
    return [Task(**doc) for doc in docs]


@router.post("", response_model=Task)
async def create_task(input: TaskCreate):
    payload = input.model_dump(exclude_none=True)
    payload["date"] = input.date or today_iso()
    item = Task(**payload)
    await db.tasks.insert_one(item.model_dump())
    return item


@router.patch("/{task_id}", response_model=Task)
async def update_task(task_id: str, input: TaskUpdate):
    result = await db.tasks.find_one_and_update(
        {"id": task_id}, {"$set": {"completed": input.completed}}, return_document=ReturnDocument.AFTER
    )
    if not result:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    return Task(**result)