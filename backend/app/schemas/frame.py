"""Pydantic schemas for Video Frame Extraction and Frame Retrieval APIs."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class FrameExtractionRequest(BaseModel):
    """Request payload for extracting frames from an uploaded video."""

    interval_seconds: Optional[float] = Field(
        default=None,
        gt=0.0,
        le=3600.0,
        description="Sampling interval in seconds (must be > 0; defaults to configured 2.0s).",
    )
    extractor: Literal["auto", "opencv", "ffmpeg"] = Field(
        default="auto",
        description="Extraction backend: 'auto' prefers FFmpeg if on PATH else OpenCV; 'ffmpeg' requires FFmpeg on PATH.",
    )
    overwrite: bool = Field(
        default=False,
        description="Whether to replace previously extracted frames (default false to prevent silent overwrites).",
    )


class ExtractedFrameInfo(BaseModel):
    """Metadata for a single extracted video frame."""

    frame_index: int
    timestamp_seconds: float
    width: int
    height: int
    mime_type: str = "image/jpeg"
    storage_key: str


class FrameExtractionSummary(BaseModel):
    """Summary returned after video frame extraction completes."""

    media_id: str
    interval_seconds: float
    extractor_used: str
    extracted_frame_count: int
    frames: List[ExtractedFrameInfo]


class FrameListResponse(BaseModel):
    """Listing of extracted frames for a media item."""

    media_id: str
    extracted_frame_count: int
    frames: List[ExtractedFrameInfo]
