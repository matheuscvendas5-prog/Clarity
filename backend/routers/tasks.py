from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument

from lib.auth import get_current_user
from lib.dates import today_iso
from lib.db import db
from models.auth import UserPublic
from models.sales import Task, TaskCreate, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[Task])
async def list_tasks(current_user: UserPublic = Depends(get_current_user)):
    docs = await db.tasks.find({"user_id": current_user.id}).sort([("completed", 1), ("date", 1), ("time", 1)]).to_list(1000)
    return [Task(**doc) for doc in docs]


@router.post("", response_model=Task)
async def create_task(input: TaskCreate, current_user: UserPublic = Depends(get_current_user)):
    payload = input.model_dump(exclude_none=True)
    payload["date"] = input.date or today_iso()
    item = Task(**payload, user_id=current_user.id)
    await db.tasks.insert_one(item.model_dump())
    return item


@router.patch("/{task_id}", response_model=Task)
async def update_task(task_id: str, input: TaskUpdate, current_user: UserPublic = Depends(get_current_user)):
    result = await db.tasks.find_one_and_update(
        {"id": task_id, "user_id": current_user.id}, {"$set": {"completed": input.completed}}, return_document=ReturnDocument.AFTER
    )
    if not result:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    return Task(**result)