"""Pydantic response schemas for the AeroResQ AI FastAPI backend."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health and AI runtime status response."""

    status: str = Field(..., examples=["ok"])
    python_version: str = Field(..., examples=["3.12.5"])
    model_status: str = Field(..., examples=["loaded"])
    model_name: str = Field(..., examples=["yolo11n.pt"])
    device: str = Field(..., examples=["cuda:0"])
    cuda_available: bool = Field(..., examples=[True])
    gpu_name: str | None = Field(
        default=None, examples=["NVIDIA GeForce RTX 3050 6GB Laptop GPU"]
    )


class DetectionItem(BaseModel):
    """Single detected human bounding box and confidence."""

    class_name: str = Field(..., examples=["person"])
    confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.8881])
    bbox_xyxy: list[float] = Field(..., min_length=4, max_length=4)


class ImageDetectionResponse(BaseModel):
    """Response payload for image human detection."""

    status: str = Field(..., examples=["success"])
    filename: str = Field(..., examples=["drone_frame.jpg"])
    total_humans: int = Field(..., ge=0, examples=[4])
    detections: list[DetectionItem]
    annotated_image_url: str = Field(
        ..., examples=["/api/outputs/abc123_annotated.jpg"]
    )
    metadata_url: str = Field(..., examples=["/api/outputs/abc123_metadata.json"])
    processing_time_seconds: float = Field(..., ge=0.0, examples=[0.142])


class FrameResult(BaseModel):
    """Per-frame video detection summary."""

    frame_number: int = Field(..., ge=0)
    timestamp_seconds: float = Field(..., ge=0.0)
    human_count: int = Field(..., ge=0)
    detections: list[DetectionItem]


class VideoDetectionResponse(BaseModel):
    """Response payload for video human detection."""

    status: str = Field(..., examples=["success"])
    filename: str = Field(..., examples=["drone_clip.mp4"])
    total_frames: int = Field(..., ge=0)
    total_detections: int = Field(..., ge=0)
    max_humans_per_frame: int = Field(..., ge=0)
    average_humans_per_frame: float = Field(..., ge=0.0)
    frame_results: list[FrameResult]
    annotated_video_url: str = Field(
        ..., examples=["/api/outputs/abc123_annotated.mp4"]
    )
    metadata_url: str = Field(..., examples=["/api/outputs/abc123_metadata.json"])
    processing_time_seconds: float = Field(..., ge=0.0, examples=[1.254])


class FrameDetectionResponse(BaseModel):
    """Lightweight response payload for real-time in-memory webcam frame detection."""

    status: str = Field(..., examples=["success"])
    frame_width: int = Field(..., gt=0, examples=[640])
    frame_height: int = Field(..., gt=0, examples=[480])
    human_count: int = Field(..., ge=0, examples=[2])
    detections: list[DetectionItem]
    inference_time_ms: float = Field(..., ge=0.0, examples=[11.42])
