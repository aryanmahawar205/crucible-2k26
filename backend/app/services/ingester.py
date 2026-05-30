import asyncio
import json
import logging
import socket
from collections import defaultdict, deque
from typing import Dict, List, Any
from datetime import datetime, timezone

from sqlalchemy import insert
from app.redis_client import RedisClient
from app.database import async_session_factory
from app.models.metric import Metric
from app.metrics import crucible_ingester_buffer_size

logger = logging.getLogger(__name__)

class TelemetryIngester:
    BATCH_SIZE = 500
    FLUSH_INTERVAL_MS = 500

    def __init__(self):
        self._buffer: List[Dict[str, Any]] = []
        self._pending_acks: Dict[str, List[str]] = defaultdict(list)
        self._lock = asyncio.Lock()

        self._recent_latencies: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self._last_requests_sent: Dict[str, int] = defaultdict(int)
        self._hostname = socket.gethostname()

    async def run(self):
        logger.info("Starting TelemetryIngester")
        await asyncio.gather(
            self._read_loop(),
            self._flush_loop(),
            self._publish_loop()
        )

    async def _ensure_consumer_group(self, redis, run_id: str):
        stream_key = f"metrics:{run_id}"
        try:
            await redis.xgroup_create(stream_key, "ingesters", id="$", mkstream=True)
        except Exception as e:
            if "BUSYGROUP" not in str(e):
                logger.error(f"Error creating consumer group for {stream_key}: {e}")

    async def _get_active_runs(self, redis) -> List[str]:
        active_runs = []
        # In a real heavy system we'd use scan, but keys is fine here since
        # runs shouldn't be too many concurrently
        keys = await redis.keys("run:*")
        for key in keys:
            key_str = key.decode('utf-8') if isinstance(key, bytes) else key
            status = await redis.hget(key_str, "status")
            if status:
                status_str = status.decode('utf-8') if isinstance(status, bytes) else status
                if status_str == "running":
                    run_id = key_str.split(":", 1)[1]
                    active_runs.append(run_id)
        return active_runs

    async def _read_loop(self):
        redis = await RedisClient.get_client()

        while True:
            try:
                active_runs = await self._get_active_runs(redis)
                if not active_runs:
                    await asyncio.sleep(1)
                    continue

                for run_id in active_runs:
                    await self._ensure_consumer_group(redis, run_id)

                streams = {f"metrics:{run_id}": ">" for run_id in active_runs}

                messages = await redis.xreadgroup(
                    "ingesters",
                    f"worker-{self._hostname}",
                    streams,
                    count=self.BATCH_SIZE,
                    block=100
                )

                if messages:
                    for stream_name, msg_list in messages:
                        stream_str = stream_name.decode('utf-8') if isinstance(stream_name, bytes) else stream_name
                        run_id = stream_str.split(":", 1)[1]

                        for msg_id, msg_data in msg_list:
                            msg_id_str = msg_id.decode('utf-8') if isinstance(msg_id, bytes) else msg_id

                            fields = {
                                k.decode('utf-8') if isinstance(k, bytes) else k:
                                v.decode('utf-8') if isinstance(v, bytes) else v
                                for k, v in msg_data.items()
                            }

                            await self._process_message(run_id, msg_id_str, fields)

            except Exception as e:
                logger.error(f"Error in read loop: {e}")
                await asyncio.sleep(1)

    async def _flush_loop(self):
        while True:
            try:
                await asyncio.sleep(self.FLUSH_INTERVAL_MS / 1000.0)
                await self._flush_buffer()
            except Exception as e:
                logger.error(f"Error in flush loop: {e}")

    async def _publish_loop(self):
        redis = await RedisClient.get_client()
        while True:
            try:
                await asyncio.sleep(1.0)
                active_runs = await self._get_active_runs(redis)
                for run_id in active_runs:
                    await self._publish_live_metrics(run_id, redis)
            except Exception as e:
                logger.error(f"Error in publish loop: {e}")

    async def _process_message(self, run_id: str, message_id: str, fields: dict):
        try:
            latency_ns = int(fields.get("latency_ns", 0))
            http_status = int(fields.get("http_status", 0))
            worker_id = str(fields.get("worker_id", ""))

            is_valid_str = str(fields.get("is_valid", "False")).lower()
            is_valid = is_valid_str in ("true", "1", "yes")

            error_reason = None

            if http_status not in {200, 400, 429, 503}:
                is_valid = False
                error_reason = f"Invalid HTTP status: {http_status}"
            elif latency_ns <= 0 or latency_ns >= 30_000_000_000:
                is_valid = False
                error_reason = f"Invalid latency: {latency_ns}"

            metric_row = {
                "run_id": run_id,
                "worker_id": worker_id,
                "latency_ns": latency_ns,
                "http_status": http_status,
                "is_valid": is_valid,
                "error_reason": error_reason,
            }

            if "ts" in fields:
                ts = int(fields["ts"])
                metric_row["recorded_at"] = datetime.fromtimestamp(ts / 1e9, tz=timezone.utc)

            redis = await RedisClient.get_client()

            async with self._lock:
                self._buffer.append(metric_row)
                self._pending_acks[run_id].append(message_id)
                self._recent_latencies[run_id].append(latency_ns)
                buffer_len = len(self._buffer)

            crucible_ingester_buffer_size.set(buffer_len)

            await redis.hincrby(f"run:{run_id}", "requests_sent", 1)

            if buffer_len >= self.BATCH_SIZE:
                await self._flush_buffer()

        except Exception as e:
            logger.error(f"Error processing message {message_id} for run {run_id}: {e}")

    async def _flush_buffer(self):
        async with self._lock:
            if not self._buffer:
                return

            rows_to_insert = self._buffer
            self._buffer = []

            crucible_ingester_buffer_size.set(0)

            acks_to_process = self._pending_acks
            self._pending_acks = defaultdict(list)

        try:
            async with async_session_factory() as db:
                await db.execute(insert(Metric), rows_to_insert)
                await db.commit()

            redis = await RedisClient.get_client()
            for run_id, msg_ids in acks_to_process.items():
                if msg_ids:
                    await redis.xack(f"metrics:{run_id}", "ingesters", *msg_ids)

        except Exception as e:
            logger.error(f"Error flushing metrics to DB: {e}")

    async def _publish_live_metrics(self, run_id: str, redis):
        async with self._lock:
            recent = list(self._recent_latencies[run_id])

        requests_sent_bytes = await redis.hget(f"run:{run_id}", "requests_sent")
        requests_sent = int(requests_sent_bytes) if requests_sent_bytes else 0

        current_tps = requests_sent - self._last_requests_sent[run_id]
        if current_tps < 0:
            current_tps = 0
        self._last_requests_sent[run_id] = requests_sent

        p50_ms = 0.0
        p99_ms = 0.0
        if recent:
            recent.sort()
            n = len(recent)
            p50_idx = int(n * 0.5)
            p99_idx = int(n * 0.99)
            p50_ms = recent[p50_idx] / 1_000_000.0
            p99_ms = recent[p99_idx] / 1_000_000.0

        payload = {
            "run_id": run_id,
            "p50_ms": p50_ms,
            "p99_ms": p99_ms,
            "current_tps": current_tps,
            "requests_sent": requests_sent
        }

        await redis.publish(f"metrics:live:{run_id}", json.dumps(payload))
