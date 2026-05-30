import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, Text, Integer, Numeric, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base

class Submission(Base):
    __tablename__ = "submissions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contestant_id = Column(UUID(as_uuid=True), ForeignKey("contestants.id"), nullable=False)
    status = Column(Text, default="pending", nullable=False) # pending|building|ready|running|scored|failed
    artifact_path = Column(Text, nullable=True)
    container_id = Column(Text, nullable=True)
    container_port = Column(Integer, nullable=True)
    score = Column(Numeric(10, 2), nullable=True)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    ready_at = Column(DateTime(timezone=True), nullable=True)
    scored_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_submissions_contestant_id_submitted_at_desc", "contestant_id", submitted_at.desc()),
    )
