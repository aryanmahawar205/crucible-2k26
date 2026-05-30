# Crucible — Agent Instructions

## Project
Distributed benchmarking platform for trading infrastructure. Accepts contestant
code submissions, sandboxes them in Docker containers, bombards them with a
concurrent bot fleet, measures latency/throughput/correctness, and streams
results to a live leaderboard.

## Stack
- Backend: Python 3.12 + FastAPI (monolith, internally modular)
- Bot Worker: Go 1.22 (separate service, goroutine worker pool)
- Frontend: React 18 + TypeScript + Vite + Recharts
- Database: PostgreSQL 16 + TimescaleDB extension
- Cache/Events: Redis 7 (Pub/Sub + Streams + Sorted Sets)
- Containers: Docker + Docker Compose v2
- ORM: SQLAlchemy 2.0 async + Alembic
- Object Storage: MinIO (S3-compatible)
- Observability: Prometheus + Grafana

## Architecture
One FastAPI monolith (backend/) with clean internal modules.
One Go service (botworker/) for load generation.
One React app (frontend/).
All wired together via docker-compose.yml.

## Rules for all agents
- Never use synchronous SQLAlchemy — always use async (AsyncSession)
- Never use print() — use Python logging module
- All config via environment variables loaded through a Settings class (pydantic-settings)
- All Docker operations via docker-py SDK, never subprocess shell commands
- Redis connections via redis-py async client
- Every FastAPI router must have a /health endpoint
- Type hints on every function signature
- No placeholder or TODO code — write the real implementation