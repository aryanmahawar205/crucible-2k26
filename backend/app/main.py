from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncio
from app.routers import submissions, benchmarks, leaderboard, websocket, health
from app.database import engine
from app.redis_client import RedisClient
import logging
from app.workers.ingester_worker import ingest
from app.workers.scoring_worker import score_worker
from app.routers.websocket import redis_broadcaster
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Keep a reference to background tasks
background_tasks = set()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    # Initialize DB (just ensuring connection pool works)
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
        logger.info("DB engine connected.")
    # Initialize Redis
    redis = await RedisClient.get_client()
    await redis.ping()
    logger.info("Redis client connected.")

    logger.info("Crucible backend ready")

    # Start the ingester worker
    ingester_task = asyncio.create_task(ingest())
    background_tasks.add(ingester_task)
    ingester_task.add_done_callback(background_tasks.discard)

    # Start the scoring worker
    scoring_task = asyncio.create_task(score_worker())
    background_tasks.add(scoring_task)
    scoring_task.add_done_callback(background_tasks.discard)

    # Start the websocket broadcaster
    broadcaster_task = asyncio.create_task(redis_broadcaster())
    background_tasks.add(broadcaster_task)
    broadcaster_task.add_done_callback(background_tasks.discard)

    yield

    logger.info("Shutting down...")

    # Cancel background tasks
    for task in background_tasks:
        task.cancel()

    await RedisClient.close()
    await engine.dispose()
    logger.info("Clean shutdown complete.")

def create_app() -> FastAPI:
    app = FastAPI(title="Crucible API", lifespan=lifespan)

    app.include_router(health.router, tags=["health"])
    app.include_router(submissions.router, prefix="/api/v1/submissions", tags=["submissions"])
    app.include_router(benchmarks.router, prefix="/api/v1", tags=["benchmarks"])
    # Note: leaderboard prefix doesn't have /api/v1 prefix based on instructions, but earlier instructions say:
    # GET /api/v1/leaderboard
    # Wait, the instruction said:
    # "GET /api/v1/leaderboard?limit=20&offset=0"
    # Looking at the original main.py, it was:
    # app.include_router(leaderboard.router, prefix="/leaderboard", tags=["leaderboard"])
    # Let me modify to prefix="/api/v1/leaderboard" to match the instruction.
    app.include_router(leaderboard.router, prefix="/api/v1/leaderboard", tags=["leaderboard"])
    app.include_router(websocket.router, prefix="/ws", tags=["websocket"])

    Instrumentator().instrument(app).expose(app)

    return app
