from uuid import UUID
from datetime import datetime, timezone
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select
from app.models.metric import RunScore, Metric
from app.models.benchmark import Benchmark
from app.models.submission import Submission
from app.models.contestant import Contestant
from app.redis_client import RedisClient
from app.metrics import crucible_leaderboard_score

class ScoringEngine:
    async def compute_score(self, db: AsyncSession, run_id: UUID) -> RunScore:
        # 1. Latency percentiles
        result = await db.execute(text("""
            SELECT
                percentile_cont(0.50) WITHIN GROUP (ORDER BY latency_ns) as p50,
                percentile_cont(0.90) WITHIN GROUP (ORDER BY latency_ns) as p90,
                percentile_cont(0.99) WITHIN GROUP (ORDER BY latency_ns) as p99
            FROM metrics WHERE run_id = :run_id AND is_valid = true
        """), {"run_id": str(run_id)})
        percentiles = result.fetchone()

        p50 = percentiles.p50 or 0
        p90 = percentiles.p90 or 0
        p99 = percentiles.p99 or 0

        # 2. TPS
        result_tps = await db.execute(text("""
            SELECT COUNT(*) / NULLIF(EXTRACT(EPOCH FROM (MAX(recorded_at) - MIN(recorded_at))), 0) as tps
            FROM metrics WHERE run_id = :run_id
        """), {"run_id": str(run_id)})
        tps_row = result_tps.fetchone()
        tps = float(tps_row.tps) if tps_row and tps_row.tps is not None else 0.0

        # 3. Error rate
        result_err = await db.execute(text("""
            SELECT COUNT(*) FILTER (WHERE is_valid = false) * 1.0 / NULLIF(COUNT(*), 0) as error_rate
            FROM metrics WHERE run_id = :run_id
        """), {"run_id": str(run_id)})
        err_row = result_err.fetchone()
        error_rate = float(err_row.error_rate) if err_row and err_row.error_rate is not None else 0.0

        valid_rate = 1.0 - error_rate
        p99_ms = p99 / 1_000_000.0

        # 4. Compute composite score
        speed_score = max(0, 400 * (1 - (p99_ms / 1000.0))) if p99_ms <= 1000.0 else 0
        stability_score = 400 * (1 - error_rate) * min(1, tps / 500.0)
        correct_score = 200 * valid_rate
        total_score = speed_score + stability_score + correct_score

        # Get submission_id
        result_run = await db.execute(select(Benchmark).where(Benchmark.id == run_id))
        run = result_run.scalars().first()
        if not run:
            return None
        submission_id = str(run.submission_id)

        # 5. Write RunScores to DB
        run_score = RunScore(
            run_id=run_id,
            p50_latency_ns=int(p50),
            p90_latency_ns=int(p90),
            p99_latency_ns=int(p99),
            avg_tps=tps,
            peak_tps=tps, # simplification
            error_rate=error_rate,
            valid_rate=valid_rate,
            speed_score=speed_score,
            stability_score=stability_score,
            correct_score=correct_score,
            total_score=total_score
        )
        db.add(run_score)
        await db.flush()

        redis = await RedisClient.get_client()

        # 6. Update Redis Sorted Set
        await redis.zadd("leaderboard", {submission_id: total_score})

        # Also update Prometheus metric for the contestant
        # We need to get contestant_id from submission to set the label
        stmt = select(Contestant.handle).select_from(Submission).join(Contestant, Submission.contestant_id == Contestant.id).where(Submission.id == run.submission_id)
        res = await db.execute(stmt)
        handle = res.scalars().first()
        if handle:
            crucible_leaderboard_score.labels(contestant=handle).set(total_score)

        # 7. Publish to Redis Pub/Sub
        rank = await redis.zrevrank("leaderboard", submission_id)
        if rank is not None:
             rank += 1 # 0-indexed to 1-indexed

        await redis.publish("leaderboard:updates", json.dumps({
            "submission_id": submission_id,
            "score": total_score,
            "p50_ms": p50 / 1_000_000.0,
            "p99_ms": p99_ms,
            "tps": tps,
            "rank": rank
        }))

        return run_score
