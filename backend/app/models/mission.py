"""Mission ORM model."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.media import UploadedMedia
    from app.models.processing_job import ProcessingJob
    from app.models.report import Report


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Mission(Base):
    """Top-level disaster response mission."""

    __tablename__ = "missions"
    __table_args__ = (
        CheckConstraint(
            "base_latitude IS NULL OR (base_latitude >= -90.0 AND base_latitude <= 90.0)",
            name="ck_missions_base_latitude_range",
        ),
        CheckConstraint(
            "base_longitude IS NULL OR (base_longitude >= -180.0 AND base_longitude <= 180.0)",
            name="ck_missions_base_longitude_range",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    disaster_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    base_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    base_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    media_items: Mapped[List["UploadedMedia"]] = relationship(
        "UploadedMedia", back_populates="mission", cascade="all, delete-orphan", passive_deletes=True
    )
    processing_jobs: Mapped[List["ProcessingJob"]] = relationship(
        "ProcessingJob", back_populates="mission", cascade="all, delete-orphan", passive_deletes=True
    )
    reports: Mapped[List["Report"]] = relationship(
        "Report", back_populates="mission", cascade="all, delete-orphan", passive_deletes=True
    )
