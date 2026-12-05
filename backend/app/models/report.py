"""Report ORM model."""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.mission import Mission


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Report(Base):
    """Generated mission summary reports."""

    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("total_human_candidates >= 0", name="ck_reports_nonnegative_humans"),
        CheckConstraint("confirmed_survivors >= 0", name="ck_reports_nonnegative_confirmed"),
        CheckConstraint("total_damage_detections >= 0", name="ck_reports_nonnegative_damage"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    mission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("missions.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    format: Mapped[str] = mapped_column(String(20), nullable=False, default="json")
    total_human_candidates: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confirmed_survivors: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_damage_detections: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    mission: Mapped["Mission"] = relationship("Mission", back_populates="reports")
