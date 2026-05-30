from fastapi import APIRouter
from datetime import datetime, timezone

router = APIRouter()

@router.get("/health")
async def get_health() -> dict:
    return {"status": "ok", "service": "health", "timestamp": datetime.now(timezone.utc).isoformat()}
