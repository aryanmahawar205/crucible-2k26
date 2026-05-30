import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, BIGINT as BigInt, Integer, Text, Boolean, DateTime, Numeric, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base

class Metric(Base):
    __tablename__ = "metrics"
    id = Column(BigInt, primary_key=True, autoincrement=True)
    run_id = Column(UUID(as_uuid=True), nullable=False)
    worker_id = Column(Text)
    latency_ns = Column(BigInt, nullable=False)
    http_status = Column(Integer)
    is_valid = Column(Boolean, default=True)
    error_reason = Column(Text, nullable=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_metrics_run_id_recorded_at_desc", "run_id", recorded_at.desc()),
    )


class RunScore(Base):
    __tablename__ = "run_scores"
    run_id = Column(UUID(as_uuid=True), ForeignKey("benchmark_runs.id"), primary_key=True)
    p50_latency_ns = Column(BigInt)
    p90_latency_ns = Column(BigInt)
    p99_latency_ns = Column(BigInt)
    avg_tps = Column(Numeric(10, 2))
    peak_tps = Column(Numeric(10, 2))
    error_rate = Column(Numeric(5, 4))
    valid_rate = Column(Numeric(5, 4))
    speed_score = Column(Numeric(6, 2))
    stability_score = Column(Numeric(6, 2))
    correct_score = Column(Numeric(6, 2))
    total_score = Column(Numeric(8, 2))
    computed_at = Column(DateTime(timezone=True), server_default=func.now())
