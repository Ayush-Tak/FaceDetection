"""
SQLAlchemy ORM models for detection sessions and ROI records.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Float,
    Integer,
    String,
    UniqueConstraint,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DetectionSession(Base):
    """A single video processing session (upload or webcam)."""

    __tablename__ = "detection_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_type: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint("source_type IN ('upload', 'webcam')"),
        nullable=False,
    )
    source_filename: Mapped[str | None] = mapped_column(String(255))
    total_frames: Mapped[int | None] = mapped_column(Integer)
    fps: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(
        String(20),
        CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed')"),
        nullable=False,
        default="pending",
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))

    # Relationship to ROI detections
    detections: Mapped[list["ROIDetection"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<DetectionSession {self.id} [{self.status}]>"


class ROIDetection(Base):
    """A single face detection result for one frame."""

    __tablename__ = "roi_detections"
    __table_args__ = (
        UniqueConstraint("session_id", "frame_number", name="uq_session_frame"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("detection_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    frame_number: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    x: Mapped[int] = mapped_column(Integer, nullable=False)
    y: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    # Back-reference
    session: Mapped["DetectionSession"] = relationship(back_populates="detections")

    def __repr__(self) -> str:
        return f"<ROIDetection frame={self.frame_number} ({self.x},{self.y},{self.width},{self.height})>"
