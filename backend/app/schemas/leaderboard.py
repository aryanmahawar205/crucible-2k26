from pydantic import BaseModel

class LeaderboardSchema(BaseModel):
    rank: int
    score: float
    class Config:
        from_attributes = True
