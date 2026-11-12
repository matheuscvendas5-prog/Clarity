from datetime import datetime

from fastapi import APIRouter, Depends

from lib.auth import get_current_user
from lib.db import db
from models.admin import FeedbackRequest, FeedbackSaved
from models.auth import UserPublic

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackSaved)
async def save_feedback(input: FeedbackRequest, current_user: UserPublic = Depends(get_current_user)):
    """One rating per user per analysis (voting again updates it). Stores no conversation content."""
    now = datetime.utcnow()
    await db.feedback.update_one(
        {"user_id": current_user.id, "analysis_id": input.analysis_id},
        {
            "$set": {
                "analysis_type": input.analysis_type,
                "rating": input.rating,
                "comment": input.comment.strip(),
                "used_fallback": input.used_fallback,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )
    return FeedbackSaved(analysis_id=input.analysis_id, rating=input.rating)
