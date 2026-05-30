import uuid
from datetime import datetime
import sqlalchemy
from sqlalchemy import BIGINT, Integer, Boolean, Text, DateTime, Numeric, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Metric(Base):
    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(BIGINT, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    worker_id: Mapped[str] = mapped_column(Text, nullable=True)
    latency_ns: Mapped[int] = mapped_column(BIGINT, nullable=False)
    http_status: Mapped[int] = mapped_column(Integer, nullable=True)
    is_valid: Mapped[bool] = mapped_column(Boolean, server_default=sqlalchemy.text("true"))
    error_reason: Mapped[str] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("idx_metrics_run_recorded", "run_id", sqlalchemy.text("recorded_at DESC")),
    )

class RunScore(Base):
    __tablename__ = "run_scores"

    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("benchmark_runs.id"), primary_key=True)
    p50_latency_ns: Mapped[int] = mapped_column(BIGINT, nullable=True)
    p90_latency_ns: Mapped[int] = mapped_column(BIGINT, nullable=True)
    p99_latency_ns: Mapped[int] = mapped_column(BIGINT, nullable=True)
    avg_tps: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    peak_tps: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    error_rate: Mapped[float] = mapped_column(Numeric(5, 4), nullable=True)
    valid_rate: Mapped[float] = mapped_column(Numeric(5, 4), nullable=True)
    speed_score: Mapped[float] = mapped_column(Numeric(6, 2), nullable=True)
    stability_score: Mapped[float] = mapped_column(Numeric(6, 2), nullable=True)
    correct_score: Mapped[float] = mapped_column(Numeric(6, 2), nullable=True)
    total_score: Mapped[float] = mapped_column(Numeric(8, 2), nullable=True)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
