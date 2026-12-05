"""Pydantic schemas for Telemetry Parsing and Geolocation Association APIs."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


PrecisionLevel = Literal[
    "EXACT_FRAME_GPS",
    "INTERPOLATED_TELEMETRY",
    "MISSION_FALLBACK",
    "UNAVAILABLE",
]


class TelemetryRecordSchema(BaseModel):
    """Normalized internal telemetry point."""

    timestamp_seconds: float
    recorded_at: Optional[datetime] = None
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    altitude_meters: Optional[float] = None
    heading_degrees: Optional[float] = Field(default=None, ge=0.0, le=360.0)
    source_reference: str


class TelemetryRejection(BaseModel):
    """Details about a rejected telemetry record."""

    record_index: int
    reason: str


class TelemetryParseSummary(BaseModel):
    """Summary of parsed and rejected telemetry records."""

    media_id: str
    format: str
    total_records: int
    valid_count: int
    rejected_count: int
    rejections: List[TelemetryRejection]
    associated_locations_count: int


class FrameLocationResponse(BaseModel):
    """Geolocation record associated with a media item or frame."""

    id: str
    media_id: str
    frame_index: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude_meters: Optional[float] = None
    heading_degrees: Optional[float] = None
    precision_level: PrecisionLevel
    source_type: str
    recorded_at: Optional[datetime] = None
