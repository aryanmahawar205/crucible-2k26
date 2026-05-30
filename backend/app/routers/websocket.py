import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import logging
from datetime import datetime, timezone

from app.redis_client import RedisClient
from app.services.leaderboard_service import LeaderboardService
from app.database import async_session_factory
from app.metrics import crucible_websocket_clients

logger = logging.getLogger(__name__)
router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)
            crucible_websocket_clients.set(len(self.active_connections))

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
                crucible_websocket_clients.set(len(self.active_connections))

    async def broadcast(self, message: str):
        async with self._lock:
            connections = list(self.active_connections)
        dead = []
        for ws in connections:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(ws)

manager = ConnectionManager()

@router.get("/health")
async def router_health() -> dict:
    return {"status": "ok", "service": "websocket", "timestamp": datetime.now(timezone.utc).isoformat()}

@router.websocket("/leaderboard")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # 1. Send immediate leaderboard snapshot
        # Use a fresh session and close it right after
        async with async_session_factory() as db:
            leaderboard_response = await LeaderboardService.get_leaderboard(db)

        snapshot_msg = {
            "type": "leaderboard_update",
            "entries": [entry.model_dump(mode='json') for entry in leaderboard_response.entries]
        }
        await websocket.send_text(json.dumps(snapshot_msg))

        # 2. Keep connection alive, actual updates come from broadcaster
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await manager.disconnect(websocket)

async def redis_broadcaster():
    """
    Background task to subscribe to Redis Pub/Sub channels and broadcast updates.
    Must run as a long-lived asyncio task started in FastAPI lifespan.
    """
    redis = await RedisClient.get_client()

    while True:
        try:
            pubsub = redis.pubsub()
            await pubsub.subscribe("leaderboard:updates")
            await pubsub.subscribe("container-events")
            await pubsub.psubscribe("metrics:live:*")

            logger.info("Started redis_broadcaster")

            async for message in pubsub.listen():
                if message["type"] in ("message", "pmessage"):
                    channel = message["channel"] if message["type"] == "message" else message["channel"]
                    data = message["data"]

                    try:
                        parsed_data = json.loads(data)
                    except json.JSONDecodeError:
                        parsed_data = {"data": data}

                    if channel == "leaderboard:updates":
                        if not isinstance(parsed_data, dict):
                            parsed_data = {"data": parsed_data}
                        parsed_data["type"] = "leaderboard_update"

                    elif channel.startswith("metrics:live:"):
                        run_id = channel.split(":")[-1]
                        if not isinstance(parsed_data, dict):
                            parsed_data = {"data": parsed_data}
                        parsed_data["type"] = "metric_pulse"
                        if "run_id" not in parsed_data:
                            parsed_data["run_id"] = run_id

                    elif channel == "container-events":
                        if not isinstance(parsed_data, dict):
                            parsed_data = {"data": parsed_data}
                        parsed_data["type"] = "container_event"

                    await manager.broadcast(json.dumps(parsed_data))

        except asyncio.CancelledError:
            logger.info("redis_broadcaster cancelled")
            break
        except Exception as e:
            logger.error(f"redis_broadcaster error: {e}. Reconnecting in 2 seconds...")
            await asyncio.sleep(2)
        finally:
            if 'pubsub' in locals():
                await pubsub.close()
