"""Pydantic schemas for Mission API endpoints."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DisasterType(str, Enum):
    """Supported disaster categories."""

    EARTHQUAKE = "earthquake"
    FLOOD = "flood"
    LANDSLIDE = "landslide"
    FIRE = "fire"
    CYCLONE = "cyclone"
    OTHER = "other"


class MissionCreate(BaseModel):
    """Request payload for creating a new disaster mission."""

    name: str = Field(..., min_length=1, max_length=150)
    disaster_type: DisasterType
    description: Optional[str] = Field(default=None, max_length=2000)
    base_latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    base_longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    location_label: Optional[str] = Field(default=None, max_length=200)

    @field_validator("name")
    @classmethod
    def validate_non_blank_name(cls, value: str) -> str:
        """Ensure mission name is not only whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Mission name must not be blank.")
        return cleaned

    @model_validator(mode="after")
    def validate_coordinate_pair(self) -> "MissionCreate":
        """Ensure base_latitude and base_longitude are supplied together."""
        has_lat = self.base_latitude is not None
        has_lon = self.base_longitude is not None
        if has_lat != has_lon:
            raise ValueError("base_latitude and base_longitude must both be provided together or both omitted.")
        return self


class MissionResponse(BaseModel):
    """Standard mission response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    disaster_type: DisasterType
    description: Optional[str] = None
    base_latitude: Optional[float] = None
    base_longitude: Optional[float] = None
    location_label: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class MissionSummaryCounts(BaseModel):
    """Aggregated counts associated with a mission."""

    media_count: int = 0
    job_count: int = 0
    human_detection_count: int = 0
    damage_detection_count: int = 0
    report_count: int = 0


class MissionDetailResponse(MissionResponse):
    """Detailed mission response including summary counts."""

    summary: MissionSummaryCounts
