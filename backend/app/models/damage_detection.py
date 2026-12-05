"""DamageDetection ORM model (Pipeline B)."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.detection_location import DetectionLocation
    from app.models.media import UploadedMedia
    from app.models.processing_job import ProcessingJob


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DamageDetection(Base):
    """Infrastructure and structural damage detections produced by Pipeline B."""

    __tablename__ = "damage_detections"
    __table_args__ = (
        CheckConstraint(
            "confidence >= 0.0 AND confidence <= 1.0",
            name="ck_damage_detections_confidence_range",
        ),
        CheckConstraint(
            "bbox_x1 >= 0.0 AND bbox_y1 >= 0.0 AND bbox_x2 >= bbox_x1 AND bbox_y2 >= bbox_y1",
            name="ck_damage_detections_valid_bbox",
        ),
        Index("ix_damage_detections_media_frame", "media_id", "frame_index"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False
    )
    media_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("uploaded_media.id", ondelete="CASCADE"), nullable=False
    )
    location_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("detection_locations.id", ondelete="SET NULL"), nullable=True
    )
    frame_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    timestamp_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    structure_label: Mapped[str] = mapped_column(String(50), nullable=False)
    damage_severity: Mapped[str] = mapped_column(String(30), nullable=False, default="unclassified")
    severity_supported: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    bbox_x1: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y1: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_x2: Mapped[float] = mapped_column(Float, nullable=False)
    bbox_y2: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False, default="unreviewed")
    operator_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    job: Mapped["ProcessingJob"] = relationship("ProcessingJob", back_populates="damage_detections")
    media: Mapped["UploadedMedia"] = relationship("UploadedMedia", back_populates="damage_detections")
    location: Mapped[Optional["DetectionLocation"]] = relationship("DetectionLocation")
