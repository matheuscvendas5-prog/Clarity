from fastapi import APIRouter, Depends

from lib.auth import get_current_user
from lib.db import db
from models.analyses import AnalysisHistory
from models.auth import UserPublic

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.get("", response_model=list[AnalysisHistory])
async def list_analyses(current_user: UserPublic = Depends(get_current_user)):
    documents = await db.analyses.find({"user_id": current_user.id}).sort("created_at", -1).to_list(100)
    return [AnalysisHistory(**document) for document in documents]