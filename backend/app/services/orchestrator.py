import json
from uuid import UUID
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.benchmark import Benchmark
from app.models.submission import Submission
from app.redis_client import RedisClient
from app.services.scoring import ScoringEngine

class BenchmarkOrchestrator:
    async def start_benchmark(self, db: AsyncSession, submission_id: UUID, concurrency: int, rps: int, duration_sec: int) -> Benchmark:
        # 1. Verify submission status is 'ready'
        result = await db.execute(select(Submission).where(Submission.id == submission_id))
        submission = result.scalars().first()
        if not submission:
            raise HTTPException(status_code=404, detail="Submission not found")
        if submission.status != 'ready':
            raise HTTPException(status_code=409, detail=f"Submission is not ready, status: {submission.status}")

        # 2. Get container info from Redis
        redis = await RedisClient.get_client()
        container_info = await redis.hgetall(f"container:{submission_id}")
        if not container_info:
            raise HTTPException(status_code=404, detail="Container info not found in Redis")

        host = container_info.get("host")
        port = container_info.get("port")
        if not host or not port:
             raise HTTPException(status_code=500, detail="Container host/port missing in Redis")

        # 3. Create BenchmarkRun record in DB with status='pending'
        run = Benchmark(
            submission_id=submission_id,
            status='pending',
            concurrency=concurrency,
            rps_target=rps,
            duration_sec=duration_sec
        )
        db.add(run)

        # 4. Update submission status to 'running'
        submission.status = 'running'
        await db.commit()
        await db.refresh(run)

        # 5. Store run state in Redis Hash
        timestamp = datetime.now(timezone.utc).isoformat()
        await redis.hset(
            f"run:{run.id}",
            mapping={
                "status": "running",
                "submission_id": str(submission_id),
                "concurrency": str(concurrency),
                "rps_target": str(rps),
                "requests_sent": "0",
                "started_at": timestamp
            }
        )

        # 6. Publish to Redis Stream 'benchmark-commands'
        await redis.xadd(
            "benchmark-commands",
            {
                "run_id": str(run.id),
                "submission_id": str(submission_id),
                "target_host": host,
                "target_port": str(port),
                "concurrency": str(concurrency),
                "duration_sec": str(duration_sec),
                "rps": str(rps)
            }
        )

        return run

    async def complete_benchmark(self, db: AsyncSession, run_id: UUID):
        # 1. Update BenchmarkRun status to 'completed', set ended_at
        result = await db.execute(select(Benchmark).where(Benchmark.id == run_id))
        run = result.scalars().first()
        if not run:
            return

        run.status = 'completed'
        run.ended_at = datetime.now(timezone.utc)

        # 2. Trigger scoring
        engine = ScoringEngine()
        scores = await engine.compute_score(db, run_id)

        # 3. Update submission status to 'scored'
        result_sub = await db.execute(select(Submission).where(Submission.id == run.submission_id))
        submission = result_sub.scalars().first()
        if submission:
            submission.status = 'scored'
            submission.scored_at = datetime.now(timezone.utc)
            if scores:
                 submission.score = scores.total_score

        await db.commit()

    async def get_run_status(self, run_id: UUID) -> dict:
        redis = await RedisClient.get_client()
        return await redis.hgetall(f"run:{run_id}")
