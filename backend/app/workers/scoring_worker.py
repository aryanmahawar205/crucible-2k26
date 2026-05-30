import asyncio
import json
import logging
from uuid import UUID
from app.redis_client import RedisClient
from app.database import async_session_factory
from app.services.orchestrator import BenchmarkOrchestrator

logger = logging.getLogger(__name__)

async def monitor_benchmark(run_id: str, duration_sec: int):
    redis = await RedisClient.get_client()
    orchestrator = BenchmarkOrchestrator()

    elapsed = 0
    poll_interval = 10

    while elapsed < duration_sec:
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval

        status = await redis.hget(f"run:{run_id}", "status")
        if status in ['completed', 'failed']:
             return # exited early

    # Duration finished, mark complete
    async with async_session_factory() as db:
        await orchestrator.complete_benchmark(db, UUID(run_id))


async def score_worker():
    redis = await RedisClient.get_client()

    # ensure stream and group exist
    try:
        await redis.xgroup_create("benchmark-commands", "orchestrator", id="0", mkstream=True)
    except Exception as e:
        if "BUSYGROUP Consumer Group name already exists" not in str(e):
             logger.warning(f"Group create error: {e}")

    logger.info("Starting scoring worker...")

    while True:
        try:
            # Read from stream
            messages = await redis.xreadgroup("orchestrator", "worker-1", {"benchmark-commands": ">"}, count=1, block=5000)

            if not messages:
                continue

            for stream, msgs in messages:
                for msg_id, msg in msgs:
                    run_id = msg.get("run_id")
                    duration_sec = int(msg.get("duration_sec", 60))

                    if run_id:
                        asyncio.create_task(monitor_benchmark(run_id, duration_sec))

                    # ACK the message
                    await redis.xack("benchmark-commands", "orchestrator", msg_id)

        except asyncio.CancelledError:
            logger.info("Scoring worker cancelled")
            break
        except Exception as e:
            logger.error(f"Error in scoring worker: {e}")
            await asyncio.sleep(5)
