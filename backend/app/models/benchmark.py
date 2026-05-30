import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, Text, Integer, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class Benchmark(Base):
    __tablename__ = "benchmark_runs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id = Column(UUID(as_uuid=True), ForeignKey("submissions.id"), nullable=False)
    status = Column(Text, default="pending", nullable=False) # pending|running|completed|failed
    concurrency = Column(Integer, nullable=False)
    rps_target = Column(Integer, nullable=False)
    duration_sec = Column(Integer, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_benchmark_runs_submission_id_started_at_desc", "submission_id", started_at.desc()),
    )
