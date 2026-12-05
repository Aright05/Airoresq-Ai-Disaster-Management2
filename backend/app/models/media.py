"""UploadedMedia ORM model."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.damage_detection import DamageDetection
    from app.models.detection_location import DetectionLocation
    from app.models.human_detection import HumanDetection
    from app.models.mission import Mission
    from app.models.processing_job import ProcessingJob


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UploadedMedia(Base):
    """Metadata for uploaded drone images, videos, and optional telemetry sidecars."""

    __tablename__ = "uploaded_media"
    __table_args__ = (
        CheckConstraint("file_size_bytes >= 0", name="ck_uploaded_media_nonnegative_size"),
        CheckConstraint("sampled_frame_count >= 0", name="ck_uploaded_media_nonnegative_frames"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    mission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    media_type: Mapped[str] = mapped_column(String(20), nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    sha256_checksum: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    telemetry_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_frames: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    video_codec: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    camera_info: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    exif_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sampled_frame_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    has_embedded_gps: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    mission: Mapped["Mission"] = relationship("Mission", back_populates="media_items")
    processing_jobs: Mapped[List["ProcessingJob"]] = relationship(
        "ProcessingJob", back_populates="media", cascade="all, delete-orphan", passive_deletes=True
    )
    locations: Mapped[List["DetectionLocation"]] = relationship(
        "DetectionLocation", back_populates="media", cascade="all, delete-orphan", passive_deletes=True
    )
    human_detections: Mapped[List["HumanDetection"]] = relationship(
        "HumanDetection", back_populates="media", cascade="all, delete-orphan", passive_deletes=True
    )
    damage_detections: Mapped[List["DamageDetection"]] = relationship(
        "DamageDetection", back_populates="media", cascade="all, delete-orphan", passive_deletes=True
    )
