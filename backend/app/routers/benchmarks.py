from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from app.database import get_db
from app.schemas.benchmark import BenchmarkCreate, BenchmarkResponse
from app.services.orchestrator import BenchmarkOrchestrator
from app.models.contestant import Contestant
from app.redis_client import RedisClient

router = APIRouter()

async def get_current_contestant(
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Contestant:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing Authorization header",
        )

    api_key = authorization.replace("Bearer ", "")
    result = await db.execute(select(Contestant).where(Contestant.api_key == api_key))
    contestant = result.scalars().first()

    if not contestant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    return contestant

@router.post("/submissions/{submission_id}/benchmark", response_model=BenchmarkResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_benchmark(
    submission_id: UUID,
    req: BenchmarkCreate,
    contestant: Contestant = Depends(get_current_contestant),
    db: AsyncSession = Depends(get_db)
):
    orchestrator = BenchmarkOrchestrator()
    run = await orchestrator.start_benchmark(
        db=db,
        submission_id=submission_id,
        concurrency=req.concurrency,
        rps=req.rps_target,
        duration_sec=req.duration_sec
    )
    return run

@router.get("/runs/{run_id}")
async def get_run(run_id: UUID, db: AsyncSession = Depends(get_db)):
    orchestrator = BenchmarkOrchestrator()
    run_status = await orchestrator.get_run_status(run_id)
    if not run_status:
        # maybe return from DB as fallback, but redis is live source of truth requested
        raise HTTPException(status_code=404, detail="Run not found in active status")
    return run_status

@router.post("/runs/{run_id}/abort")
async def abort_run(run_id: UUID, authorization: str = Header(None)):
    if not authorization or authorization != "Bearer admin":
         raise HTTPException(status_code=403, detail="Admin only")

    redis = await RedisClient.get_client()
    await redis.hset(f"run:{run_id}", "status", "failed")
    await redis.publish("benchmark:abort", str(run_id))
    return {"status": "aborted"}

@router.get("/health")
async def router_health() -> dict:
    return {"status": "ok", "service": "benchmarks", "timestamp": datetime.now(timezone.utc).isoformat()}
