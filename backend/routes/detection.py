"""Image/video human detection and output download endpoints."""

from __future__ import annotations

from fastapi import APIRouter, File, Query, UploadFile
from fastapi.responses import FileResponse

from backend.schemas import (
    FrameDetectionResponse,
    ImageDetectionResponse,
    VideoDetectionResponse,
)
from backend.services.detection_service import (
    detect_frame_bytes,
    detect_uploaded_image,
    detect_uploaded_video,
    resolve_output_file,
)

router = APIRouter(prefix="/api", tags=["Detection"])


@router.post(
    "/detect/image",
    response_model=ImageDetectionResponse,
    summary="Detect visible humans in an uploaded image",
    description="Validates the uploaded image, runs YOLO11n person detection, generates an annotated image and JSON metadata, and returns detection details.",
)
async def detect_image(
    file: UploadFile = File(..., description="Drone image file (.jpg, .jpeg, .png, .bmp, .webp)."),
) -> ImageDetectionResponse:
    """Run human detection on an uploaded image."""
    return await detect_uploaded_image(file)


@router.post(
    "/detect/video",
    response_model=VideoDetectionResponse,
    summary="Detect visible humans frame-by-frame in an uploaded video",
    description="Validates the uploaded video, runs frame-by-frame YOLO11n person detection, exports an annotated MP4 and JSON metadata, and returns per-frame counts.",
)
async def detect_video(
    file: UploadFile = File(..., description="Drone video file (.mp4, .avi, .mov, .mkv, .webm)."),
) -> VideoDetectionResponse:
    """Run frame-by-frame human detection on an uploaded video."""
    return await detect_uploaded_video(file)


@router.post(
    "/detect/frame",
    response_model=FrameDetectionResponse,
    summary="Detect visible humans in a single webcam JPEG frame",
    description="Decodes an uploaded JPEG frame in memory without writing files to disk and returns bounding boxes, confidences, human count, and inference latency.",
)
async def detect_frame(
    file: UploadFile = File(..., description="Single JPEG webcam frame (.jpg / .jpeg)."),
) -> FrameDetectionResponse:
    """Run in-memory human detection on a single JPEG frame."""
    return await detect_frame_bytes(file)


@router.get(
    "/outputs/{file_id}",
    summary="Retrieve or download an annotated output file",
    description="Serves generated annotated images, videos, or JSON metadata by safe server-generated file identifier.",
)
def get_output_file(
    file_id: str,
    download: bool = Query(
        default=False,
        description="Set to true to force browser file download via Content-Disposition attachment.",
    ),
) -> FileResponse:
    """Serve an annotated image, video, or metadata JSON file."""
    target_path, media_type = resolve_output_file(file_id)
    if download:
        return FileResponse(
            path=target_path,
            media_type=media_type,
            filename=target_path.name,
        )
    return FileResponse(path=target_path, media_type=media_type)
