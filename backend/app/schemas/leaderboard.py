from pydantic import BaseModel, ConfigDict
from uuid import UUID
from typing import List, Optional
from decimal import Decimal

class RunMetrics(BaseModel):
    p50_ms: Optional[int]
    p90_ms: Optional[int]
    p99_ms: Optional[int]
    avg_tps: Optional[Decimal]
    error_rate: Optional[Decimal]
    valid_rate: Optional[Decimal]

    model_config = ConfigDict(from_attributes=True)

class LeaderboardEntry(BaseModel):
    rank: int
    contestant_id: UUID
    handle: str
    best_score: Decimal
    best_submission_id: UUID
    metrics: RunMetrics

    model_config = ConfigDict(from_attributes=True)

class LeaderboardResponse(BaseModel):
    entries: List[LeaderboardEntry]

    model_config = ConfigDict(from_attributes=True)
