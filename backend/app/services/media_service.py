"""Service layer for mission media upload, storage, and listing."""

from pathlib import Path
from typing import List

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.detection_location import DetectionLocation
from app.models.media import UploadedMedia
from app.models.mission import Mission
from app.schemas.media import MediaResponse
from app.services.file_validation_service import validate_upload_metadata, verify_file_signature
from app.services.metadata_service import extract_media_metadata
from app.utils.file_storage import (
    compute_sha256_file,
    generate_media_storage_relative_path,
    resolve_storage_path,
    safe_remove_path,
)

_CHUNK_SIZE = 1024 * 1024  # 1 MB


def _to_media_response(record: UploadedMedia) -> MediaResponse:
    """Map an UploadedMedia ORM instance to a sanitized MediaResponse."""
    return MediaResponse(
        id=record.id,
        mission_id=record.mission_id,
        filename=record.filename,
        media_type=record.media_type,
        mime_type=record.mime_type,
        sha256_checksum=record.sha256_checksum,
        storage_key=record.file_path,
        telemetry_path=record.telemetry_path,
        file_size_bytes=record.file_size_bytes,
        width=record.width,
        height=record.height,
        duration_seconds=record.duration_seconds,
        fps=record.fps,
        total_frames=record.total_frames,
        video_codec=record.video_codec,
        camera_info=record.camera_info,
        exif_timestamp=record.exif_timestamp,
        sampled_frame_count=record.sampled_frame_count,
        has_embedded_gps=record.has_embedded_gps,
        uploaded_at=record.uploaded_at,
    )


async def upload_mission_media(
    mission_id: str,
    upload_file: UploadFile,
    db: Session,
) -> MediaResponse:
    """Validate, securely store, inspect metadata, and persist an uploaded media file."""
    mission = db.get(Mission, mission_id)
    if mission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    validated = validate_upload_metadata(upload_file)
    settings = get_settings()
    max_bytes = settings.max_upload_size_bytes

    media_id, relative_path = generate_media_storage_relative_path(mission_id, validated.extension)
    target_path: Path = resolve_storage_path(relative_path)
    media_dir = target_path.parent
    media_dir.mkdir(parents=True, exist_ok=True)

    total_bytes = 0
    try:
        with target_path.open("wb") as out_handle:
            while True:
                chunk = await upload_file.read(_CHUNK_SIZE)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=f"Uploaded file exceeds maximum allowed size of {max_bytes} bytes.",
                    )
                out_handle.write(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )

        verify_file_signature(target_path, validated.extension)
        checksum = compute_sha256_file(target_path)
        meta = extract_media_metadata(target_path, validated.media_type)

        has_gps = bool(meta.exif_gps and meta.exif_gps.has_valid_gps)
        sampled_frames = 1 if validated.media_type == "image" else 0

        media_record = UploadedMedia(
            id=media_id,
            mission_id=mission_id,
            filename=validated.original_filename,
            media_type=validated.media_type,
            mime_type=validated.mime_type,
            sha256_checksum=checksum,
            file_path=relative_path,
            file_size_bytes=total_bytes,
            width=meta.width,
            height=meta.height,
            duration_seconds=meta.duration_seconds,
            fps=meta.fps,
            total_frames=meta.total_frames,
            video_codec=meta.video_codec,
            camera_info=meta.camera_info,
            exif_timestamp=meta.exif_timestamp,
            sampled_frame_count=sampled_frames,
            has_embedded_gps=has_gps,
        )
        db.add(media_record)
        db.flush()

        if has_gps and meta.exif_gps is not None:
            location_record = DetectionLocation(
                media_id=media_record.id,
                frame_index=0,
                latitude=meta.exif_gps.latitude,
                longitude=meta.exif_gps.longitude,
                altitude_meters=meta.exif_gps.altitude_meters,
                precision_level="EXACT_FRAME_GPS",
                source_type="exif",
                recorded_at=meta.exif_gps.gps_timestamp,
            )
            db.add(location_record)

        db.commit()
        db.refresh(media_record)
        return _to_media_response(media_record)
    except Exception:
        db.rollback()
        safe_remove_path(media_dir)
        raise
    finally:
        await upload_file.close()


def list_mission_media(mission_id: str, db: Session) -> List[MediaResponse]:
    """List all uploaded media belonging to the requested mission, newest first."""
    mission = db.get(Mission, mission_id)
    if mission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found.")

    stmt = (
        select(UploadedMedia)
        .where(UploadedMedia.mission_id == mission_id)
        .order_by(UploadedMedia.uploaded_at.desc(), UploadedMedia.id.desc())
    )
    records = list(db.scalars(stmt).all())
    return [_to_media_response(record) for record in records]
