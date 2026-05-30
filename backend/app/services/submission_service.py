import uuid
import asyncio
from typing import List, Optional
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from minio import Minio
from urllib.parse import urlparse

from app.models.submission import Submission
from app.config import settings
from app.redis_client import RedisClient
from app.metrics import crucible_submissions_total

# Initialize MinIO client
parsed_minio_url = urlparse(settings.MINIO_URL)
minio_client = Minio(
    parsed_minio_url.netloc,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=parsed_minio_url.scheme == "https"
)

def _upload_to_minio_sync(object_name: str, file: UploadFile):
    # Ensure bucket exists
    if not minio_client.bucket_exists(settings.MINIO_BUCKET):
        minio_client.make_bucket(settings.MINIO_BUCKET)

    # Determine size
    size = getattr(file, "size", None)
    if size is None:
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)

    minio_client.put_object(
        bucket_name=settings.MINIO_BUCKET,
        object_name=object_name,
        data=file.file,
        length=size
    )

async def create_submission(db: AsyncSession, contestant_id: uuid.UUID, file: UploadFile, language: str) -> Submission:
    submission_id = uuid.uuid4()
    object_path = f"submissions/{submission_id}/code.tar.gz"

    # Upload to MinIO in a separate thread to not block the event loop
    await asyncio.to_thread(_upload_to_minio_sync, object_path, file)

    submission = Submission(
        id=submission_id,
        contestant_id=contestant_id,
        status="pending",
        artifact_path=object_path
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)

    crucible_submissions_total.labels(status="pending").inc()

    redis = await RedisClient.get_client()
    await redis.xadd(
        "submission-events",
        {
            "id": str(submission_id),
            "action": "build",
            "artifact_path": object_path,
            "language": language
        }
    )

    return submission

async def get_submission(db: AsyncSession, submission_id: uuid.UUID) -> Optional[Submission]:
    result = await db.execute(select(Submission).where(Submission.id == submission_id))
    return result.scalars().first()

async def list_submissions(db: AsyncSession, contestant_id: uuid.UUID) -> List[Submission]:
    result = await db.execute(select(Submission).where(Submission.contestant_id == contestant_id).order_by(Submission.submitted_at.desc()))
    return list(result.scalars().all())
