from pydantic import BaseModel, ConfigDict
from typing import List
from uuid import UUID

class LeaderboardEntry(BaseModel):
    contestant_id: UUID
    handle: str
    best_score: float

    model_config = ConfigDict(from_attributes=True)

class LeaderboardResponse(BaseModel):
    entries: List[LeaderboardEntry]

    model_config = ConfigDict(from_attributes=True)
