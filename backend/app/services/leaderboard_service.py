import json
from decimal import Decimal
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.redis_client import RedisClient
from app.models.submission import Submission
from app.models.contestant import Contestant
from app.models.benchmark import Benchmark
from app.models.metric import RunScore
from app.schemas.leaderboard import LeaderboardResponse, LeaderboardEntry, RunMetrics

class LeaderboardService:
    @staticmethod
    async def get_leaderboard(db: AsyncSession, limit: int = 20, offset: int = 0) -> LeaderboardResponse:
        redis = await RedisClient.get_client()

        cache_key = f"leaderboard_cache:{limit}:{offset}"
        cached = await redis.get(cache_key)
        if cached:
            try:
                return LeaderboardResponse.model_validate_json(cached)
            except Exception:
                pass

        end = offset + limit - 1
        items = await redis.zrevrange("leaderboard", offset, end, withscores=True)

        if not items:
            return LeaderboardResponse(entries=[])

        entries = []
        submission_ids = []
        scores_map = {}
        for submission_id_bytes, score in items:
            submission_id = submission_id_bytes if isinstance(submission_id_bytes, str) else submission_id_bytes.decode('utf-8')
            try:
                sub_uuid = UUID(submission_id)
                submission_ids.append(sub_uuid)
                scores_map[sub_uuid] = score
            except ValueError:
                continue

        if not submission_ids:
            return LeaderboardResponse(entries=[])

        # Optimize DB query with IN clause
        # Since we just want the best score for each submission, and we know we only have 1 best per submission,
        # we can join and fetch all matching records.
        # But a single submission might have multiple Benchmark runs.
        # Let's rely on distinct on submission_id or just filtering and getting the max.
        # Given PostgreSQL, we could use DISTINCT ON.
        # Alternatively, fetch all and pick the best in memory.
        stmt = (
            select(Submission, Contestant, Benchmark, RunScore)
            .join(Contestant, Submission.contestant_id == Contestant.id)
            .join(Benchmark, Submission.id == Benchmark.submission_id)
            .join(RunScore, Benchmark.id == RunScore.run_id)
            .where(Submission.id.in_(submission_ids))
            .order_by(Benchmark.submission_id, RunScore.total_score.desc().nulls_last())
        )

        result = await db.execute(stmt)
        rows = result.all()

        # Keep only the best row per submission
        best_rows = {}
        for sub, cont, bm, rs in rows:
            if sub.id not in best_rows:
                best_rows[sub.id] = (sub, cont, bm, rs)

        for i, sub_uuid in enumerate(submission_ids):
            if sub_uuid in best_rows:
                sub, cont, bm, rs = best_rows[sub_uuid]
                score = scores_map[sub_uuid]

                metrics = RunMetrics(
                    p50_ms=(rs.p50_latency_ns // 1_000_000) if rs.p50_latency_ns else None,
                    p90_ms=(rs.p90_latency_ns // 1_000_000) if rs.p90_latency_ns else None,
                    p99_ms=(rs.p99_latency_ns // 1_000_000) if rs.p99_latency_ns else None,
                    avg_tps=rs.avg_tps,
                    error_rate=rs.error_rate,
                    valid_rate=rs.valid_rate
                )

                entry = LeaderboardEntry(
                    rank=offset + i + 1,
                    contestant_id=cont.id,
                    handle=cont.handle,
                    best_score=Decimal(str(score)),
                    best_submission_id=sub.id,
                    metrics=metrics
                )
                entries.append(entry)

        response = LeaderboardResponse(entries=entries)

        await redis.set(cache_key, response.model_dump_json(), ex=5)

        if limit == 20 and offset == 0:
            await redis.set("leaderboard_cache", response.model_dump_json(), ex=5)

        return response

    @staticmethod
    async def get_rank(submission_id: str) -> Optional[int]:
        redis = await RedisClient.get_client()
        rank = await redis.zrevrank("leaderboard", submission_id)
        if rank is not None:
            return rank + 1
        return None
