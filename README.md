# Crucible

> Distributed benchmarking and sandboxing platform for stress-testing trading infrastructure under extreme market conditions.

Crucible is a high-performance distributed systems platform designed to evaluate contestant-built trading infrastructure under realistic exchange workloads.

The platform securely deploys user-submitted exchange engines inside isolated sandboxes, launches a distributed fleet of synthetic trading bots, and measures system behavior in real time across latency, throughput, stability, and correctness dimensions.

Built for the **IICPC Summer Hackathon 2026**.

---

# Core Features

## Secure Sandboxed Execution

- Containerized deployment pipeline
- Runtime isolation with gVisor
- CPU and memory quotas
- Read-only filesystem enforcement
- Network namespace isolation

## Distributed Load Generation

- Horizontally scalable bot fleet
- Concurrent WebSocket and REST traffic simulation
- Realistic trading patterns and burst scenarios
- Adaptive benchmark scaling

## Real-Time Telemetry Pipeline

- High-throughput event ingestion
- Streaming metrics architecture powered by Redpanda
- p50 / p90 / p99 latency tracking
- TPS and stability measurement

## Correctness Validation

- Price-time priority verification
- Fill accuracy checks
- Order replay and consistency validation
- Deterministic benchmark replay support

## Live Analytics Dashboard

- Real-time leaderboard
- Streaming benchmark statistics
- Dynamic contestant rankings
- Live infrastructure monitoring

---

# System Architecture

```text
                          +-------------------+
                          |    Frontend UI    |
                          |   Leaderboard     |
                          +---------+---------+
                                    |
                           WebSocket Stream
                                    |
                        +-----------v-----------+
                        |      API Gateway      |
                        +-----------+-----------+
                                    |
        +---------------------------+---------------------------+
        |                           |                           |
        v                           v                           v

+-------------------+    +----------------------+    +----------------------+
| Submission        |    | Benchmark            |    | Metrics &            |
| Service           |    | Orchestrator         |    | Validation Engine    |
+---------+---------+    +----------+-----------+    +----------+-----------+
          |                           |                           |
          v                           v                           v

+-------------------+    +----------------------+    +----------------------+
| Sandbox Runtime   |    | Distributed          |    | Redpanda Event       |
|                   |    | Bot Fleet            |    | Streaming            |
+-------------------+    +----------------------+    +----------------------+
```

---

# Tech Stack

| Layer | Technology |
|---|---|
| Backend Services | Go |
| Internal RPC | gRPC |
| Container Runtime | Docker + gVisor |
| Orchestration | Kubernetes |
| Event Streaming | Redpanda |
| Metrics Storage | TimescaleDB |
| Cache Layer | Redis |
| Observability | Prometheus + Grafana |
| API Gateway | Envoy Proxy |
| Frontend | React + Tailwind CSS |

---

# Benchmark Metrics

Crucible evaluates submissions across multiple dimensions.

## Latency

- p50 latency
- p90 latency
- p99 latency
- Acknowledgment time

## Throughput

- Sustained TPS
- Peak TPS
- Failure thresholds

## Stability

- Crash detection
- Timeout frequency
- Connection reliability

## Correctness

- FIFO price-time priority
- Execution consistency
- Order book validation

---

# Benchmark Flow

```text
Code Upload
    ↓
Sandboxed Deployment
    ↓
Distributed Load Generation
    ↓
Telemetry Ingestion
    ↓
Metrics Aggregation
    ↓
Correctness Validation
    ↓
Real-Time Scoring
    ↓
Leaderboard Update
```

---

# Repository Structure

```text
/crucible
│
├── gateway/
├── submission-service/
├── sandbox-runtime/
├── benchmark-orchestrator/
├── bot-workers/
├── telemetry-ingester/
├── metrics-processor/
├── correctness-validator/
├── replay-engine/
├── leaderboard-service/
│
├── frontend/
│
├── infra/
│   ├── terraform/
│   ├── kubernetes/
│   └── docker/
│
└── docs/
```

---

# Infrastructure Goals

Crucible is designed around the following engineering goals:

- Low-latency processing
- Horizontal scalability
- Fault isolation
- Reproducible benchmarks
- Event-driven architecture
- Distributed observability
- Deterministic validation

---

# Security & Isolation

Each contestant submission runs inside an isolated sandbox environment with:

- Restricted system calls
- CPU pinning
- Memory limits
- Filesystem isolation
- Runtime sandboxing via gVisor
- Non-privileged containers

---

# Future Improvements

- Native FIX protocol support
- Multi-region benchmark clusters
- Chaos engineering support
- Kernel-bypass networking
- FPGA simulation support
- Distributed replay pipelines

---

# Local Development

## Prerequisites

- Docker
- Kubernetes
- Go 1.24+
- Node.js
- Redpanda
- TimescaleDB

## Start Development Environment

```bash
make bootstrap
```

## Run Services

```bash
make dev
```

## Run Benchmark Suite

```bash
make benchmark
```

---

# Observability

Crucible includes built-in monitoring support for:

- Prometheus metrics scraping
- Grafana dashboards
- Distributed tracing
- Real-time TPS visualization
- Queue lag monitoring

---

# Philosophy

Crucible is built around one principle:

> Trading infrastructure should be tested under pressure, not assumptions.

---

# Team

Built for the **IICPC Summer Hackathon 2026**.
