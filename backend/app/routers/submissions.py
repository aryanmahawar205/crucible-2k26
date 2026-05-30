from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
import uuid
from datetime import datetime, timezone

from app.database import get_db
from app.models.contestant import Contestant
from app.schemas.submission import SubmissionResponse
from app.services.submission_service import create_submission, get_submission, list_submissions
from app.services.container_manager import ContainerManager

router = APIRouter()

async def get_current_contestant(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Contestant:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing Authorization header",
        )

    api_key = authorization.replace("Bearer ", "")
    result = await db.execute(select(Contestant).where(Contestant.api_key == api_key))
    contestant = result.scalars().first()

    if not contestant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    return contestant


@router.post("/", response_model=SubmissionResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_code(
    code: UploadFile = File(...),
    language: str = Form(...),
    contestant: Contestant = Depends(get_current_contestant),
    db: AsyncSession = Depends(get_db)
):
    submission = await create_submission(db, contestant.id, code, language)
    return submission

@router.get("/{submission_id}", response_model=SubmissionResponse)
async def read_submission(
    submission_id: uuid.UUID,
    contestant: Contestant = Depends(get_current_contestant),
    db: AsyncSession = Depends(get_db)
):
    submission = await get_submission(db, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    if submission.contestant_id != contestant.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this submission")
    return submission

@router.get("/", response_model=List[SubmissionResponse])
async def list_contestant_submissions(
    contestant: Contestant = Depends(get_current_contestant),
    db: AsyncSession = Depends(get_db)
):
    submissions = await list_submissions(db, contestant.id)
    return submissions

@router.get("/{submission_id}/stats")
async def get_submission_stats(
    submission_id: uuid.UUID,
    contestant: Contestant = Depends(get_current_contestant),
    db: AsyncSession = Depends(get_db)
):
    submission = await get_submission(db, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    if submission.contestant_id != contestant.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this submission")

    if not submission.container_id:
        return {"cpu_percent": 0.0, "memory_mb": 0.0}

    cm = ContainerManager()
    stats = await cm.get_container_stats(submission.container_id)
    return stats

@router.get("/health")
async def health_check():
    return {"status": "ok", "service": "submissions", "timestamp": datetime.now(timezone.utc).isoformat()}
