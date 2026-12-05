"""Pydantic schemas for Media Upload and Listing APIs."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class MediaResponse(BaseModel):
    """Sanitized media metadata response (never exposes absolute filesystem paths)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    mission_id: str
    filename: str
    media_type: str
    mime_type: Optional[str] = None
    sha256_checksum: Optional[str] = None
    storage_key: str
    telemetry_path: Optional[str] = None
    file_size_bytes: int
    width: Optional[int] = None
    height: Optional[int] = None
    duration_seconds: Optional[float] = None
    fps: Optional[float] = None
    total_frames: Optional[int] = None
    video_codec: Optional[str] = None
    camera_info: Optional[str] = None
    exif_timestamp: Optional[datetime] = None
    sampled_frame_count: int
    has_embedded_gps: bool
    uploaded_at: datetime
