from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime, timezone

from app.database import get_db
from app.services.leaderboard_service import LeaderboardService
from app.schemas.leaderboard import LeaderboardResponse

router = APIRouter()

@router.get("", response_model=LeaderboardResponse)
async def get_leaderboard(limit: int = 20, offset: int = 0, db: AsyncSession = Depends(get_db)):
    """
    Returns LeaderboardResponse (reads cache first, then DB)
    """
    return await LeaderboardService.get_leaderboard(db, limit, offset)

@router.get("/{submission_id}/rank")
async def get_rank(submission_id: str):
    """
    Returns {"rank": int, "submission_id": str}
    """
    rank = await LeaderboardService.get_rank(submission_id)
    if rank is None:
        raise HTTPException(status_code=404, detail="Submission not found in leaderboard")
    return {"rank": rank, "submission_id": submission_id}

@router.get("/health")
async def router_health() -> dict:
    return {"status": "ok", "service": "leaderboard", "timestamp": datetime.now(timezone.utc).isoformat()}
