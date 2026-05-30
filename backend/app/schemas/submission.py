from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
from uuid import UUID

class SubmissionCreate(BaseModel):
    artifact_path: Optional[str] = None
    container_id: Optional[str] = None
    container_port: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)

class SubmissionStatus(BaseModel):
    status: str
    score: Optional[float] = None
    ready_at: Optional[datetime] = None
    scored_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class SubmissionResponse(SubmissionCreate, SubmissionStatus):
    id: UUID
    contestant_id: UUID
    submitted_at: datetime

    model_config = ConfigDict(from_attributes=True)
