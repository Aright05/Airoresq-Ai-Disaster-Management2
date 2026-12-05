"""ProcessingJob ORM model."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.damage_detection import DamageDetection
    from app.models.human_detection import HumanDetection
    from app.models.media import UploadedMedia
    from app.models.mission import Mission


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProcessingJob(Base):
    """Tracks independent executions of Pipeline A and Pipeline B."""

    __tablename__ = "processing_jobs"
    __table_args__ = (
        CheckConstraint(
            "progress_percent >= 0.0 AND progress_percent <= 100.0",
            name="ck_processing_jobs_progress_range",
        ),
        CheckConstraint(
            "confidence_threshold >= 0.0 AND confidence_threshold <= 1.0",
            name="ck_processing_jobs_confidence_range",
        ),
        Index("ix_processing_jobs_mission_status", "mission_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    mission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    media_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("uploaded_media.id", ondelete="CASCADE"), nullable=False
    )
    pipeline_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    progress_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False, default="not_loaded")
    device_used: Mapped[str] = mapped_column(String(20), nullable=False, default="not_started")
    confidence_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=0.35)
    sample_fps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    mission: Mapped["Mission"] = relationship("Mission", back_populates="processing_jobs")
    media: Mapped["UploadedMedia"] = relationship("UploadedMedia", back_populates="processing_jobs")
    human_detections: Mapped[List["HumanDetection"]] = relationship(
        "HumanDetection", back_populates="job", cascade="all, delete-orphan", passive_deletes=True
    )
    damage_detections: Mapped[List["DamageDetection"]] = relationship(
        "DamageDetection", back_populates="job", cascade="all, delete-orphan", passive_deletes=True
    )
