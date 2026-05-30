from fastapi import APIRouter
router = APIRouter()
@router.get("/health")
async def router_health() -> dict: return {"status": "ok"}
