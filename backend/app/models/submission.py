import uuid
from datetime import datetime
import sqlalchemy
from sqlalchemy import Text, DateTime, Integer, Numeric, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    contestant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("contestants.id"), nullable=False)
    status: Mapped[str] = mapped_column(Text, server_default="pending")
    artifact_path: Mapped[str] = mapped_column(Text, nullable=True)
    container_id: Mapped[str] = mapped_column(Text, nullable=True)
    container_port: Mapped[int] = mapped_column(Integer, nullable=True)
    score: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ready_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_submissions_contestant_submitted", "contestant_id", sqlalchemy.text("submitted_at DESC")),
    )
