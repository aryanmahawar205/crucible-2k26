from pydantic import BaseModel, ConfigDict
from typing import Optional
from uuid import UUID

class RunMetrics(BaseModel):
    run_id: UUID
    p50_ms: Optional[float] = None
    p90_ms: Optional[float] = None
    p99_ms: Optional[float] = None
    avg_tps: Optional[float] = None
    error_rate: Optional[float] = None
    valid_rate: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)
