"""Video frame extraction and frame retrieval endpoints."""

from fastapi import APIRouter, Body, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.frame import FrameExtractionRequest, FrameExtractionSummary, FrameListResponse
from app.services.frame_extraction_service import (
    extract_video_frames,
    get_extracted_frame_path,
    list_extracted_frames,
)

router = APIRouter(prefix="/media/{media_id}", tags=["Frames"])


@router.post(
    "/extract-frames",
    response_model=FrameExtractionSummary,
    summary="Extract sampled frames from an uploaded video",
    description=(
        "Extract frames at a configurable interval (default 2.0 seconds) using OpenCV or FFmpeg. "
        "Note: Frame extraction is preprocessing only and does not perform AI detection."
    ),
)
def extract_frames(
    media_id: str,
    payload: FrameExtractionRequest = Body(default_factory=FrameExtractionRequest),
    db: Session = Depends(get_db),
) -> FrameExtractionSummary:
    """Trigger video frame extraction for a media item."""
    return extract_video_frames(media_id=media_id, request=payload, db=db)


@router.get(
    "/frames",
    response_model=FrameListResponse,
    summary="List extracted frames for a media item",
)
def get_frames_list(media_id: str, db: Session = Depends(get_db)) -> FrameListResponse:
    """Return metadata for all extracted frames of a media item."""
    return list_extracted_frames(media_id=media_id, db=db)


@router.get(
    "/frames/{frame_index}",
    summary="Retrieve a specific extracted frame image",
    responses={
        200: {"content": {"image/jpeg": {}}},
        404: {"description": "Media or frame index not found"},
    },
)
def get_frame_image(media_id: str, frame_index: int, db: Session = Depends(get_db)) -> FileResponse:
    """Serve an extracted JPEG frame securely by media ID and frame index."""
    frame_path = get_extracted_frame_path(media_id=media_id, frame_index=frame_index, db=db)
    return FileResponse(path=frame_path, media_type="image/jpeg")
