from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
from uuid import UUID

class BenchmarkCreate(BaseModel):
    concurrency: int
    rps_target: int
    duration_sec: int

    model_config = ConfigDict(from_attributes=True)

class BenchmarkStatus(BaseModel):
    status: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class BenchmarkResponse(BenchmarkCreate, BenchmarkStatus):
    id: UUID
    submission_id: UUID

    model_config = ConfigDict(from_attributes=True)
