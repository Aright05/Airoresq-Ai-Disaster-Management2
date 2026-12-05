"""Telemetry upload, parsing, and frame geolocation association endpoints."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.detection_location import DetectionLocation
from app.models.media import UploadedMedia
from app.schemas.telemetry import FrameLocationResponse, TelemetryParseSummary
from app.services.frame_extraction_service import list_extracted_frames
from app.services.geolocation_service import associate_media_frames_with_telemetry
from app.services.telemetry_service import parse_telemetry_file
from app.utils.file_storage import resolve_storage_path, safe_remove_path

router = APIRouter(prefix="/media/{media_id}", tags=["Telemetry & Geolocation"])

_ALLOWED_TELEMETRY_EXTS = {".srt", ".csv", ".json"}
_CHUNK_SIZE = 1024 * 1024  # 1 MB


@router.post(
    "/telemetry",
    response_model=TelemetryParseSummary,
    summary="Upload and parse drone telemetry sidecar (SRT, CSV, JSON)",
    description=(
        "Uploads a telemetry file (.srt, .csv, or .json) for an existing media item using bounded "
        "chunked streaming, validates every record, and associates coordinates with extracted frames "
        "using exact matching or bounded linear interpolation (max gap 10.0s by default)."
    ),
)
async def upload_and_associate_telemetry(
    media_id: str,
    file: UploadFile = File(..., description="Telemetry file (.srt, .csv, or .json)"),
    db: Session = Depends(get_db),
) -> TelemetryParseSummary:
    """Parse a telemetry file and associate GPS locations with extracted media frames."""
    media = db.get(UploadedMedia, media_id)
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in _ALLOWED_TELEMETRY_EXTS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported telemetry extension '{ext}'. Allowed: .srt, .csv, .json.",
        )

    settings = get_settings()
    max_bytes = settings.max_upload_size_bytes

    rel_telemetry = f"missions/{media.mission_id}/{media.id}/telemetry{ext}"
    target_path = resolve_storage_path(rel_telemetry)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    had_existing_file = target_path.exists()
    temp_path = target_path.with_suffix(f"{ext}.tmp")

    total_bytes = 0
    try:
        with temp_path.open("wb") as out_handle:
            while True:
                chunk = await file.read(_CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=f"Telemetry file exceeds maximum allowed size of {max_bytes} bytes.",
                    )
                out_handle.write(chunk)

        if total_bytes == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Telemetry file is empty.")

        try:
            parsed = parse_telemetry_file(temp_path, file_format=ext.lstrip("."))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        temp_path.replace(target_path)

        media.telemetry_path = rel_telemetry
        if parsed.valid_records:
            media.has_embedded_gps = True

        frames_info = list_extracted_frames(media_id=media.id, db=db).frames
        source_type = f"{parsed.format}_log"

        associated_count = associate_media_frames_with_telemetry(
            media=media,
            frames_info=frames_info,
            telemetry_records=parsed.valid_records,
            source_type=source_type,
            db=db,
        )
        db.commit()
    except Exception:
        db.rollback()
        safe_remove_path(temp_path)
        if not had_existing_file:
            safe_remove_path(target_path)
        raise
    finally:
        await file.close()

    return TelemetryParseSummary(
        media_id=media.id,
        format=parsed.format,
        total_records=len(parsed.valid_records) + len(parsed.rejections),
        valid_count=len(parsed.valid_records),
        rejected_count=len(parsed.rejections),
        rejections=parsed.rejections,
        associated_locations_count=associated_count,
    )


@router.get(
    "/locations",
    response_model=List[FrameLocationResponse],
    summary="List geolocation records associated with a media item",
)
def list_media_locations(media_id: str, db: Session = Depends(get_db)) -> List[FrameLocationResponse]:
    """Return all DetectionLocation rows for a media item ordered by frame_index."""
    media = db.get(UploadedMedia, media_id)
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")

    stmt = (
        select(DetectionLocation)
        .where(DetectionLocation.media_id == media_id)
        .order_by(DetectionLocation.frame_index.asc())
    )
    rows = list(db.scalars(stmt).all())
    return [
        FrameLocationResponse(
            id=row.id,
            media_id=row.media_id,
            frame_index=row.frame_index,
            latitude=row.latitude,
            longitude=row.longitude,
            altitude_meters=row.altitude_meters,
            heading_degrees=row.heading_degrees,
            precision_level=row.precision_level,  # type: ignore[arg-type]
            source_type=row.source_type,
            recorded_at=row.recorded_at,
        )
        for row in rows
    ]
