"""Mission media upload and listing endpoints."""

from typing import List

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.media import MediaResponse
from app.services.media_service import list_mission_media, upload_mission_media

router = APIRouter(prefix="/missions/{mission_id}/media", tags=["Media"])


@router.post(
    "",
    response_model=MediaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload drone image or video to a mission",
    description=(
        "Upload a drone image (.jpg, .jpeg, .png) or video (.mp4) to an existing mission. "
        "Validates extension, MIME type, magic-byte signature, and configurable max upload size (default 500 MB). "
        "Extracts technical metadata and EXIF GPS (when present) without exposing absolute server paths."
    ),
)
async def upload_media(
    mission_id: str,
    file: UploadFile = File(..., description="Drone image (.jpg, .jpeg, .png) or video (.mp4)"),
    db: Session = Depends(get_db),
) -> MediaResponse:
    """Upload and inspect a drone media file for a mission."""
    return await upload_mission_media(mission_id=mission_id, upload_file=file, db=db)


@router.get(
    "",
    response_model=List[MediaResponse],
    summary="List media uploaded to a mission",
)
def get_mission_media(mission_id: str, db: Session = Depends(get_db)) -> List[MediaResponse]:
    """Return all uploaded media items for the specified mission."""
    return list_mission_media(mission_id=mission_id, db=db)
