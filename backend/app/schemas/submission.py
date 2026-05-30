from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional
from decimal import Decimal

class SubmissionCreate(BaseModel):
    contestant_id: UUID

class SubmissionResponse(BaseModel):
    id: UUID
    contestant_id: UUID
    status: str
    artifact_path: Optional[str]
    container_id: Optional[str]
    container_port: Optional[int]
    score: Optional[Decimal]
    submitted_at: datetime
    ready_at: Optional[datetime]
    scored_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)

class SubmissionStatus(BaseModel):
    id: UUID
    status: str
    score: Optional[Decimal]

    model_config = ConfigDict(from_attributes=True)
