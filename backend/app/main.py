from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.routers import submissions, benchmarks, leaderboard, websocket, health
from app.database import engine
from app.redis_client import RedisClient
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    # Initialize DB (just ensuring connection pool works)
    async with engine.begin() as conn:
        logger.info("DB engine connected.")
    # Initialize Redis
    await RedisClient.get_client()
    logger.info("Redis client connected.")

    yield

    logger.info("Shutting down...")
    await RedisClient.close()
    await engine.dispose()
    logger.info("Clean shutdown complete.")

def create_app() -> FastAPI:
    app = FastAPI(title="Crucible API", lifespan=lifespan)

    app.include_router(health.router, tags=["health"])
    app.include_router(submissions.router, prefix="/submissions", tags=["submissions"])
    app.include_router(benchmarks.router, prefix="/benchmarks", tags=["benchmarks"])
    app.include_router(leaderboard.router, prefix="/leaderboard", tags=["leaderboard"])
    app.include_router(websocket.router, prefix="/ws", tags=["websocket"])

    return app
