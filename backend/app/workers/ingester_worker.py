import asyncio
import logging
from sqlalchemy import select

from app.redis_client import RedisClient
from app.services.container_manager import ContainerManager
from app.database import async_session_factory
from app.models.submission import Submission
from app.services.ingester import TelemetryIngester

logger = logging.getLogger(__name__)

async def ingest():
    # Start the telemetry ingester as a long-running background task
    telemetry_ingester = TelemetryIngester()
    telemetry_task = asyncio.create_task(telemetry_ingester.run())

    # Track the background task
    _tasks = getattr(asyncio, "_background_tasks", set())
    _tasks.add(telemetry_task)
    telemetry_task.add_done_callback(_tasks.discard)
    setattr(asyncio, "_background_tasks", _tasks)

    redis = await RedisClient.get_client()
    stream_name = "submission-events"
    group_name = "container-manager"

    # Create consumer group if it doesn't exist
    try:
        await redis.xgroup_create(stream_name, group_name, id="0", mkstream=True)
    except Exception as e:
        if "BUSYGROUP Consumer Group name already exists" not in str(e):
            logger.error(f"Error creating consumer group: {e}")

    container_manager = ContainerManager()

    logger.info("Ingester worker started, waiting for messages...")
    while True:
        try:
            # Read messages
            messages = await redis.xreadgroup(group_name, "ingester-1", {stream_name: ">"}, count=1, block=5000)
            if not messages:
                continue

            for stream, msg_list in messages:
                for msg_id, msg_data in msg_list:
                    action = msg_data.get("action")
                    if action == "build":
                        submission_id = msg_data.get("id")
                        artifact_path = msg_data.get("artifact_path")
                        language = msg_data.get("language", "unknown")

                        logger.info(f"Processing submission {submission_id}")
                        try:
                            # Build and run container
                            result = await container_manager.build_and_run(submission_id, artifact_path, language)
                            port = result["port"]
                            container_id = result["container_id"]

                            # Update DB
                            async with async_session_factory() as db:
                                stmt = select(Submission).where(Submission.id == submission_id)
                                submission = (await db.execute(stmt)).scalars().first()
                                if submission:
                                    submission.status = "ready"
                                    submission.container_port = port
                                    submission.container_id = container_id
                                    await db.commit()

                            # Update Redis
                            await redis.hset(f"container:{submission_id}", mapping={"status": "running", "port": str(port)})

                            # Publish ready event
                            await redis.xadd(
                                stream_name,
                                {
                                    "id": submission_id,
                                    "action": "ready",
                                    "port": str(port)
                                }
                            )

                            # Start watching container in background
                            task = asyncio.create_task(container_manager.watch_container(submission_id, container_id))
                            _tasks = getattr(asyncio, "_background_tasks", set())
                            _tasks.add(task)
                            task.add_done_callback(_tasks.discard)
                            setattr(asyncio, "_background_tasks", _tasks)

                            logger.info(f"Submission {submission_id} ready on port {port}")
                        except Exception as e:
                            logger.error(f"Error processing submission {submission_id}: {e}")
                            # Update DB and Redis on failure
                            async with async_session_factory() as db:
                                stmt = select(Submission).where(Submission.id == submission_id)
                                submission = (await db.execute(stmt)).scalars().first()
                                if submission:
                                    submission.status = "failed"
                                    await db.commit()

                            await redis.hset(f"container:{submission_id}", "status", "failed")

                    # Acknowledge the message regardless of success/failure
                    await redis.xack(stream_name, group_name, msg_id)

        except Exception as e:
            logger.error(f"Ingester worker error: {e}")
            await asyncio.sleep(5)
