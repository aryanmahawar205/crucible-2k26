import asyncio
import json
import tarfile
import tempfile
import os
import time
import socket
from typing import Dict, Any

import docker
import aiohttp
from minio import Minio
from urllib.parse import urlparse

from app.config import settings
from app.redis_client import RedisClient
from app.metrics import crucible_container_boot_seconds

class ContainerManager:
    def __init__(self):
        self.client = docker.from_env()
        parsed_minio_url = urlparse(settings.MINIO_URL)
        self.minio_client = Minio(
            parsed_minio_url.netloc,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=parsed_minio_url.scheme == "https"
        )

    def _get_free_port(self) -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', 0))
            return s.getsockname()[1]

    def _build_and_run_sync(self, submission_id: str, artifact_path: str, language: str) -> dict:
        # 1. Download artifact from MinIO to a temp directory and ensure cleanup
        with tempfile.TemporaryDirectory() as temp_dir:
            tar_path = os.path.join(temp_dir, "code.tar.gz")

            self.minio_client.fget_object(
                bucket_name=settings.MINIO_BUCKET,
                object_name=artifact_path,
                file_path=tar_path
            )

            extract_dir = os.path.join(temp_dir, "extracted")
            os.makedirs(extract_dir, exist_ok=True)
            with tarfile.open(tar_path, "r:gz") as tar:
                tar.extractall(path=extract_dir)

            # 2. Build Docker image
            image_tag = f"crucible-submission-{submission_id}"
            self.client.images.build(path=extract_dir, tag=image_tag, rm=True)

            # 3. Create dedicated Docker network
            network_name = f"sandbox-net-{submission_id}"
            network = self.client.networks.create(network_name, driver="bridge")

            # 4. Run container
            # auto-assign a free port on host, map to container port 8080
            host_port = self._get_free_port()

            container = self.client.containers.run(
                image=image_tag,
                name=f"submission-{submission_id}",
                network=network_name,
                cpu_quota=50000,
                cpu_period=100000,
                mem_limit="512m",
                pids_limit=100,
                read_only=True,
                tmpfs={"/tmp": ""},
                cap_drop=["ALL"],
                security_opt=["no-new-privileges:true"],
                ports={'8080/tcp': host_port},
                detach=True
            )

            return {
                "container_id": container.id,
                "port": host_port,
                "host": "localhost"
            }

    async def build_and_run(self, submission_id: str, artifact_path: str, language: str) -> dict:
        start_time = time.time()
        result = await asyncio.to_thread(self._build_and_run_sync, submission_id, artifact_path, language)

        port = result["port"]
        host = result["host"]

        # 5. Health check: GET http://localhost:{port}/health
        # Retry 10 times with 3s backoff. Raise if never healthy.
        healthy = False
        async with aiohttp.ClientSession() as session:
            for _ in range(10):
                try:
                    async with session.get(f"http://{host}:{port}/health") as response:
                        if response.status == 200:
                            healthy = True
                            break
                except Exception:
                    pass
                await asyncio.sleep(3)

        if not healthy:
            # Clean up before raising
            await self.stop_and_remove(submission_id)
            raise Exception(f"Container for submission {submission_id} failed health check")

        boot_duration = time.time() - start_time
        crucible_container_boot_seconds.observe(boot_duration)

        return result

    def _stop_and_remove_sync(self, submission_id: str):
        # Stop and remove the container
        container_name = f"submission-{submission_id}"
        try:
            container = self.client.containers.get(container_name)
            container.stop(timeout=1)
            container.remove(force=True)
        except docker.errors.NotFound:
            pass

        # Remove the Docker network
        network_name = f"sandbox-net-{submission_id}"
        try:
            network = self.client.networks.get(network_name)
            network.remove()
        except docker.errors.NotFound:
            pass

        # Remove the built image
        image_tag = f"crucible-submission-{submission_id}"
        try:
            self.client.images.remove(image_tag, force=True)
        except docker.errors.ImageNotFound:
            pass

    async def stop_and_remove(self, submission_id: str):
        await asyncio.to_thread(self._stop_and_remove_sync, submission_id)

    def _get_container_stats_sync(self, container_id: str) -> dict:
        try:
            container = self.client.containers.get(container_id)
            stats = container.stats(stream=False)

            # Calculate CPU percent
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - stats['precpu_stats']['cpu_usage']['total_usage']
            system_cpu_delta = stats['cpu_stats'].get('system_cpu_usage', 0) - stats['precpu_stats'].get('system_cpu_usage', 0)

            cpu_percent = 0.0
            if system_cpu_delta > 0 and cpu_delta > 0:
                cpu_percent = (cpu_delta / system_cpu_delta) * len(stats['cpu_stats']['cpu_usage'].get('percpu_usage', [1])) * 100.0

            # Calculate memory MB
            memory_usage = stats['memory_stats'].get('usage', 0)
            memory_mb = memory_usage / (1024 * 1024)

            return {
                "cpu_percent": round(cpu_percent, 2),
                "memory_mb": round(memory_mb, 2)
            }
        except Exception:
            return {"cpu_percent": 0.0, "memory_mb": 0.0}

    async def get_container_stats(self, container_id: str) -> dict:
        return await asyncio.to_thread(self._get_container_stats_sync, container_id)

    def _check_container_status_sync(self, container_id: str) -> str:
        try:
            container = self.client.containers.get(container_id)
            return container.status
        except docker.errors.NotFound:
            return "not_found"
        except Exception:
            return "error"

    async def watch_container(self, submission_id: str, container_id: str):
        redis = await RedisClient.get_client()
        while True:
            await asyncio.sleep(5)
            status = await asyncio.to_thread(self._check_container_status_sync, container_id)

            # If container exits unexpectedly
            if status in ["exited", "dead", "not_found"]:
                await redis.hset(f"container:{submission_id}", "status", "crashed")
                await redis.publish("container-events", json.dumps({"submission_id": submission_id, "event": "crashed"}))
                break
