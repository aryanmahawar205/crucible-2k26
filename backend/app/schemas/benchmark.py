from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Optional

class BenchmarkCreate(BaseModel):
    submission_id: UUID
    concurrency: int
    rps_target: int
    duration_sec: int

class BenchmarkResponse(BaseModel):
    id: UUID
    submission_id: UUID
    status: str
    concurrency: int
    rps_target: int
    duration_sec: int
    started_at: Optional[datetime]
    ended_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)

class BenchmarkStatus(BaseModel):
    id: UUID
    status: str
    started_at: Optional[datetime]
    ended_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)
