<div align="center">

```
   ██████╗██████╗ ██╗   ██╗ ██████╗██╗██████╗ ██╗     ███████╗
  ██╔════╝██╔══██╗██║   ██║██╔════╝██║██╔══██╗██║     ██╔════╝
  ██║     ██████╔╝██║   ██║██║     ██║██████╔╝██║     █████╗
  ██║     ██╔══██╗██║   ██║██║     ██║██╔══██╗██║     ██╔══╝
  ╚██████╗██║  ██║╚██████╔╝╚██████╗██║██████╔╝███████╗███████╗
   ╚═════╝╚═╝  ╚═╝ ╚═════╝  ╚═════╝╚═╝╚═════╝ ╚══════╝╚══════╝
```

**Distributed Benchmarking & Hosting Platform for Trading Infrastructure**

*Upload. Sandbox. Bombard. Score. Repeat.*

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Go](https://img.shields.io/badge/Go-1.22-00ADD8?style=flat-square&logo=go&logoColor=white)](https://golang.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-latest-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Redis](https://img.shields.io/badge/Redis-7.0-DC382D?style=flat-square&logo=redis&logoColor=white)](https://redis.io)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docker.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat-square&logo=postgresql&logoColor=white)](https://postgresql.org)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)](https://reactjs.org)
[![TimescaleDB](https://img.shields.io/badge/TimescaleDB-latest-FDB515?style=flat-square)](https://timescale.com)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square)](LICENSE)

</div>

---

## What is Crucible?

Crucible is a **distributed benchmarking and hosting platform** built to evaluate contestant-submitted trading infrastructure under real exchange workloads.

You upload a matching engine or orderbook server. Crucible containerizes it in a hardened sandbox, arms a fleet of distributed bots, and unleashes thousands of concurrent orders against your endpoints — measuring every microsecond of latency, every dropped packet, and every correctness violation. Results stream live to a dynamic leaderboard. The best systems survive. The rest get melted down.

> *In metallurgy, a crucible is a vessel that subjects materials to extreme heat to test their purity. We do the same to code.*

Built for the **IICPC Summer Hackathon 2026** — a competition that explicitly demands high-performance systems engineering, distributed architecture, and real observability. Not a demo-to-win hackathon.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Crucible Platform                             │
│                                                                       │
│  [Browser] ──WS──► [WebSocket Hub] ◄── Redis Pub/Sub                 │
│      │                                        │                       │
│      └──HTTP──► [FastAPI Gateway]──┬──► [Submission Service]         │
│                                    │         └──► [Container Manager] │
│                                    │                   │ docker-py    │
│                                    └──► [Benchmark Orchestrator]     │
│                                                  │                    │
│                                           [Bot Dispatcher]            │
│                                           (Redis Stream cmd)          │
│                                                  │                    │
│                               ┌──────────────────┼──────────────┐    │
│                          [Worker 1]          [Worker 2]    [Worker N] │
│                          (Go goroutines bombard contestant container) │
│                               └──────────────────┼──────────────┘    │
│                                                  │                    │
│                                          Redis Stream                 │
│                                          metrics:{run_id}             │
│                                                  │                    │
│                                      [Telemetry Ingester]             │
│                                      (async consumer group)           │
│                                                  │                    │
│                                 ┌────────────────┤                    │
│                                 │                │                    │
│                        [TimescaleDB]     [Scoring Engine]             │
│                        (raw metrics)             │                    │
│                                        [Leaderboard]                  │
│                                        Redis Sorted Set               │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Core Features

### Submission & Sandboxing Engine
- Accepts contestant code in **Go, Rust, or C++** as Docker images or source tarballs
- Builds and deploys submissions in **fully isolated containers** using `docker-py` SDK — dedicated network per submission, dropped Linux capabilities, seccomp profiles, read-only filesystem
- Enforces strict **resource limits** via cgroups v2: 50% CPU quota, 512MB memory ceiling, 100 PID limit
- Async container supervisor watches for crashes, OOM kills, and hangs — publishes events to Redis in real time

### Distributed Bot Fleet
- **Go-based goroutine worker pool** — the one component that demands Go's concurrency primitives
- Configurable traffic profiles: concurrency, requests/sec, duration, order mix (Limit / Market / Cancel)
- Rate-controlled dispatch via `time.Ticker` — no thundering herd, no event loop bottleneck
- Horizontally scalable: bot workers are stateless processes sharing a Redis Streams work queue (`BRPOP`)
- **HDR Histogram** for accurate p50/p90/p99 computation without sorting overhead

### Telemetry & Validation Pipeline
- Nanosecond-precision latency measurement per request
- Redis Streams consumer group decouples hot-path metric collection from database writes
- Correctness validation: HTTP schema checks, fill price bounds, order acknowledgment verification
- Async batch-flush to TimescaleDB every 500ms — bulk inserts, never ORM row-by-row
- At-least-once delivery: messages only ACKed after successful DB commit

### Real-Time Leaderboard
- Composite scoring: **Speed (400 pts)** + **Stability (400 pts)** + **Correctness (200 pts)**
- Redis Sorted Set for O(log N) score updates — never a `ORDER BY` query on every rank change
- WebSocket hub: live leaderboard streams to all connected browser clients simultaneously
- Rank delta indicators (↑3, ↓1) animate as benchmarks run

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| Backend | **Python 3.12 + FastAPI** | All application services — async, modular monolith |
| Bot Worker | **Go 1.22** | Load generation only — goroutine worker pool, HDR histogram |
| Frontend | **React 18 + TypeScript + Vite** | Dashboard, leaderboard, live charts |
| Charts | **Recharts** | Real-time latency + TPS visualisation |
| Primary Database | **PostgreSQL 16** | Submissions, runs, scores — source of truth |
| Time-Series | **TimescaleDB** (extension) | Raw metric events — hypertables, `time_bucket` queries |
| Cache & Events | **Redis 7** | Pub/Sub · Streams · Sorted Sets — three use cases, one service |
| ORM | **SQLAlchemy 2.0 async + Alembic** | Async DB access, schema migrations |
| Object Storage | **MinIO** | S3-compatible artifact storage, runs in Docker |
| Containerisation | **Docker + Compose v2** | Entire platform: `docker compose up --build` |
| Observability | **Prometheus + Grafana** | Pull-based metrics, pre-built dashboards |
| Logging | **Python logging + structured JSON** | Per-service structured output |

---

## Why Go for the Bot Worker?

Every other service in Crucible is Python + FastAPI — chosen because it's readable, well-known in SDE interviews, and fast to build correctly with async/await.

The bot worker is the single exception. Here's why:

Python's event loop is I/O-bound and runs on one thread. When you need to fire 1,000 concurrent HTTP requests *with nanosecond-precision timing and zero GIL contention*, goroutines are the right tool. A Go worker pool with a `time.Ticker` rate limiter and `sync/atomic` counters is both simpler to write and orders of magnitude more accurate than anything achievable in Python for this specific workload.

This is a deliberate engineering decision, not a complexity flex. The bot worker is intentionally small and isolated — one binary, one job.

---

## Repository Structure

```
crucible/
├── backend/                  # Python + FastAPI monolith
│   ├── app/
│   │   ├── main.py           # App factory, lifespan, router registration
│   │   ├── config.py         # Pydantic-settings, all config from env
│   │   ├── database.py       # Async SQLAlchemy engine + session factory
│   │   ├── redis_client.py   # Async redis-py client singleton
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic v2 request/response schemas
│   │   ├── routers/          # FastAPI routers (submissions, benchmarks, leaderboard, ws)
│   │   ├── services/         # Business logic (container_manager, orchestrator, scoring...)
│   │   └── workers/          # Background async tasks (ingester, scoring worker)
│   ├── migrations/           # Alembic migration versions
│   ├── requirements.txt
│   └── Dockerfile
│
├── botworker/                # Go load generator
│   ├── main.go               # Entry point, Redis connection, graceful shutdown
│   ├── internal/
│   │   ├── dispatcher/       # Redis Streams consumer, job dispatch
│   │   ├── worker/           # Goroutine worker pool, HTTP client, HDR histogram
│   │   └── metrics/          # Prometheus metrics endpoint (:9090)
│   ├── go.mod
│   └── Dockerfile
│
├── frontend/                 # React + TypeScript dashboard
│   ├── src/
│   │   ├── components/       # Leaderboard, MetricChart, SubmissionForm, ContainerStatus
│   │   ├── hooks/            # useWebSocket, useLeaderboard
│   │   ├── api/              # REST client (axios)
│   │   └── types/            # TypeScript interfaces for all WS events
│   ├── package.json
│   └── Dockerfile
│
├── infra/
│   ├── prometheus.yml        # Scrape config for backend + botworker
│   └── grafana/              # Provisioned datasources + dashboards
│
├── AGENTS.md                 # Jules agent instructions (do not delete)
├── docker-compose.yml        # Full platform definition
├── docker-compose.dev.yml    # Local dev overrides (hot reload)
├── Makefile                  # up, down, migrate, seed, logs, test-upload
└── .env.example              # All required environment variables
```

---

## Getting Started

### Prerequisites

- **GitHub Codespaces** (recommended — select 4-core / 8GB machine type or higher)
- **Or** Docker Desktop locally (Mac / Windows / Linux)
- Go 1.22+ and Node 20+ are only needed if running services outside Docker

> All services run entirely via Docker Compose. No local Python, Go, or Node install
> is required for normal usage — just Docker.

### Quickstart

```bash
# 1. Clone the repository
https://github.com/aryanmahawar205/crucible-2k26.git
cd crucible

# 2. Set up environment
cp .env.example .env
# Edit .env if needed — defaults work for local/Codespaces

# 3. Start the entire platform
make up
# Equivalent to: docker compose up --build -d

# 4. Run database migrations
make migrate

# 5. Seed test data (creates 3 test contestants, prints their API keys)
make seed

# Platform is now running:
#   Backend API     → http://localhost:8000
#   API Docs        → http://localhost:8000/docs
#   React Dashboard → http://localhost:3000
#   Grafana         → http://localhost:3001  (admin / admin)
#   MinIO Console   → http://localhost:9001
```

> **Codespaces note:** Ports are auto-forwarded. Go to the **Ports** tab in your terminal
> panel and set ports 8000, 3000, and 3001 to **Public** visibility so the frontend
> can reach the backend.

### Submit Your First Server

```bash
# Use the test API key printed by make seed, or the default dev key
export API_KEY="test-key-dev"

# Package your server as a tarball
tar -czf my-engine.tar.gz ./my-matching-engine/

# Upload submission
curl -X POST http://localhost:8000/api/v1/submissions \
  -H "Authorization: Bearer $API_KEY" \
  -F "code=@my-engine.tar.gz" \
  -F "language=go"

# Response:
# { "submission_id": "uuid", "status": "pending", "estimated_ready_sec": 45 }

# Check status
curl http://localhost:8000/api/v1/submissions/{submission_id} \
  -H "Authorization: Bearer $API_KEY"

# Start benchmark when status is "ready"
curl -X POST http://localhost:8000/api/v1/submissions/{submission_id}/benchmark \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{ "concurrency": 200, "duration_sec": 60, "rps": 500 }'

# Watch results live at http://localhost:3000
```

### Makefile Reference

```bash
make up            # Build and start all services in background
make down          # Stop all services and remove volumes
make logs          # Tail logs for backend + botworker
make migrate       # Run Alembic migrations
make seed          # Create test contestants and print API keys
make test-upload   # POST a sample tarball to the submissions endpoint
make leaderboard   # Pretty-print current leaderboard from the API
make grafana       # Open Grafana in browser
make build         # Build all Docker images without starting
```

---

## API Reference

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/submissions` | Upload contestant code (multipart) |
| `GET` | `/api/v1/submissions/{id}` | Get submission status |
| `GET` | `/api/v1/submissions/{id}/stats` | Live container CPU + memory |
| `POST` | `/api/v1/submissions/{id}/benchmark` | Start a benchmark run |
| `GET` | `/api/v1/runs/{run_id}` | Live run metrics snapshot |
| `POST` | `/api/v1/runs/{run_id}/abort` | Abort an active benchmark (admin) |
| `GET` | `/api/v1/leaderboard` | Current leaderboard (cached 5s) |
| `GET` | `/api/v1/leaderboard/{id}/rank` | Rank for a specific submission |
| `GET` | `/docs` | Interactive Swagger UI |

### WebSocket

Connect to `ws://localhost:8000/ws/leaderboard` for live updates.

```jsonc
// Full snapshot — sent on connect and on every rank change
{
  "type": "leaderboard_update",
  "entries": [
    {
      "rank": 1,
      "contestant": "alice",
      "score": 892.5,
      "p50_ms": 2.1,
      "p99_ms": 18.7,
      "tps": 847,
      "error_rate": 0.002,
      "valid_rate": 0.998,
      "delta_rank": -2
    }
  ]
}

// Live metric pulse — sent every 1s during an active benchmark
{
  "type": "metric_pulse",
  "run_id": "uuid",
  "contestant": "alice",
  "p50_ms": 4.2,
  "p99_ms": 18.7,
  "current_tps": 487,
  "total_requests": 29220,
  "error_rate": 0.0013,
  "elapsed_sec": 58
}

// Benchmark completed
{
  "type": "run_completed",
  "run_id": "uuid",
  "final_score": 731.4,
  "rank": 3
}

// Container lifecycle event
{
  "type": "container_event",
  "submission_id": "uuid",
  "event": "started | crashed | oom_killed | timeout"
}
```

---

## Scoring

```
Speed Score     (0 – 400 pts)  →  based on p99 latency        lower latency = higher score
Stability Score (0 – 400 pts)  →  based on error rate + TPS
Correctness     (0 – 200 pts)  →  based on validation pass rate

Total = Speed + Stability + Correctness     [max: 1000 pts]
```

Scores are stored in TimescaleDB and recomputable from raw telemetry without re-running benchmarks.

---

## Sandbox Security Model

Every contestant container runs with these enforced constraints:

```
✓ Dedicated Docker network        no cross-submission communication
✓ CPU quota: 50% of one core      cgroups v2 CPUQuota=50000
✓ Memory hard limit: 512 MB       OOMKill enabled
✓ PID limit: 100                  no fork bombs
✓ Read-only root filesystem        --read-only flag
✓ /tmp writable via tmpfs only     --tmpfs /tmp
✓ All Linux capabilities dropped   --cap-drop=ALL
✓ No privilege escalation          --no-new-privileges
✓ Docker default seccomp profile   + ptrace / mount restrictions
```

---

## Observability

Crucible instruments itself with Prometheus metrics on every service.

| Metric | Description |
|--------|-------------|
| `crucible_submissions_total` | Total submissions by status |
| `crucible_benchmark_duration_seconds` | Benchmark run duration histogram |
| `crucible_bot_requests_total` | Requests sent by bot fleet |
| `crucible_ingester_buffer_size` | Current telemetry ingester buffer depth |
| `crucible_container_boot_seconds` | Container provisioning latency |
| `crucible_websocket_clients` | Active dashboard WebSocket connections |
| `crucible_leaderboard_score` | Current scores per contestant |

Grafana dashboards are pre-provisioned at `http://localhost:3001` (admin / admin).

---

## Service Health Checks

Every service exposes a `/health` endpoint:

```bash
curl http://localhost:8000/health
# {"status": "ok", "service": "crucible-backend", "timestamp": "2026-05-30T..."}
```

Docker Compose health checks are configured for all stateful services (PostgreSQL, Redis, backend). The backend waits for a healthy DB and Redis before accepting traffic.

---

## Scaling

```bash
# Scale bot workers for more concurrent load
docker compose up --scale botworker=5 -d

# Scale telemetry ingesters for higher metric throughput
docker compose up --scale ingester=3 -d
```

Bot workers and telemetry ingesters are stateless — they share Redis Streams work queues and consumer groups. Adding more instances scales linearly with no coordination required.

---

## Development

```bash
# Start only infrastructure (DB, Redis, MinIO)
docker compose up postgres redis minio -d

# Run backend with hot reload (requires: pip install -r backend/requirements.txt)
cd backend && uvicorn app.main:app --reload --port 8000

# Run frontend dev server (requires: npm install in frontend/)
cd frontend && npm run dev

# Or use the dev compose override (hot reload for backend + frontend)
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
```

---

## Built At

**IICPC Summer Hackathon 2026** — *May 9 – June 10, 2026*

Crucible was designed and built for the IICPC challenge: architect a distributed platform capable of secure multi-tenant code execution, high-concurrency load generation, and real-time performance telemetry streaming. The engineering emphasis was on correctness, resilience, and systems depth — not demo polish.

---

## License

MIT © 2026 — See [LICENSE](LICENSE) for details.

---

<div align="center">

*If your orderbook survives Crucible, it can survive anything.*

</div>
