"""Video frame extraction and retrieval service using OpenCV and optional FFmpeg."""

from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import threading
from typing import Iterator, List

import cv2
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.media import UploadedMedia
from app.schemas.frame import ExtractedFrameInfo, FrameExtractionRequest, FrameExtractionSummary, FrameListResponse
from app.services.geolocation_service import associate_media_frames_with_telemetry
from app.services.telemetry_service import parse_telemetry_file
from app.utils.ffmpeg_utils import get_ffmpeg_path, is_ffmpeg_available
from app.utils.file_storage import get_frames_dir, resolve_storage_path, safe_remove_path

_MANIFEST_FILENAME = "manifest.json"

# Process-local per-media concurrency guard (single-process uvicorn/FastAPI only;
# does not provide distributed locking across multiple OS worker processes).
_LOCKS_GUARD = threading.Lock()
_MEDIA_LOCKS: dict[str, tuple[threading.Lock, int]] = {}


@contextmanager
def _acquire_media_lock(media_id: str) -> Iterator[None]:
    """Acquire a per-media process-local lock and clean up when no waiters remain."""
    with _LOCKS_GUARD:
        lock, refcount = _MEDIA_LOCKS.get(media_id, (threading.Lock(), 0))
        _MEDIA_LOCKS[media_id] = (lock, refcount + 1)

    lock.acquire()
    try:
        yield
    finally:
        lock.release()
        with _LOCKS_GUARD:
            cur_lock, cur_count = _MEDIA_LOCKS[media_id]
            if cur_count <= 1:
                _MEDIA_LOCKS.pop(media_id, None)
            else:
                _MEDIA_LOCKS[media_id] = (cur_lock, cur_count - 1)


def _manifest_path(frames_dir: Path) -> Path:
    return frames_dir / _MANIFEST_FILENAME


def _load_manifest(frames_dir: Path) -> List[ExtractedFrameInfo]:
    manifest = _manifest_path(frames_dir)
    if not manifest.exists():
        return []
    try:
        raw = json.loads(manifest.read_text(encoding="utf-8"))
        return [ExtractedFrameInfo(**item) for item in raw]
    except (OSError, json.JSONDecodeError, ValueError):
        return []


def _extract_with_opencv(
    video_path: Path,
    frames_dir: Path,
    mission_id: str,
    media_id: str,
    interval_seconds: float,
) -> List[ExtractedFrameInfo]:
    """Stream video frames sequentially with OpenCV without loading video into RAM."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to open video file for frame extraction.",
        )

    extracted: List[ExtractedFrameInfo] = []
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if fps <= 0.0 or total_frames <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Video has no valid frame rate or duration for extraction.",
            )

        step_frames = max(1, int(round(fps * interval_seconds)))
        raw_idx = 0
        out_idx = 0

        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                break

            if raw_idx % step_frames == 0:
                height, width = frame.shape[:2]
                filename = f"frame_{out_idx:06d}.jpg"
                out_path = frames_dir / filename
                ok = cv2.imwrite(str(out_path), frame)
                if not ok:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Failed to write extracted frame image.",
                    )
                rel_key = f"missions/{mission_id}/{media_id}/frames/{filename}"
                extracted.append(
                    ExtractedFrameInfo(
                        frame_index=out_idx,
                        timestamp_seconds=round(raw_idx / fps, 3),
                        width=int(width),
                        height=int(height),
                        mime_type="image/jpeg",
                        storage_key=rel_key,
                    )
                )
                out_idx += 1

            raw_idx += 1

        if not extracted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No decodable frames were found in the video.",
            )
        return extracted
    finally:
        cap.release()


def _extract_with_ffmpeg(
    video_path: Path,
    frames_dir: Path,
    mission_id: str,
    media_id: str,
    interval_seconds: float,
) -> List[ExtractedFrameInfo]:
    """Extract frames using FFmpeg subprocess argument list (never shell=True)."""
    ffmpeg_bin = get_ffmpeg_path()
    if ffmpeg_bin is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FFmpeg is required for this extraction mode but was not found on system PATH.",
        )

    output_pattern = str(frames_dir / "frame_%06d.jpg")
    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"fps=1/{interval_seconds}",
        "-start_number",
        "0",
        "-q:v",
        "2",
        output_pattern,
    ]
    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=300)
    except (subprocess.SubprocessError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="FFmpeg failed to decode or extract frames from the video.",
        ) from exc

    frame_files = sorted(frames_dir.glob("frame_*.jpg"))
    if not frame_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No frames were produced by FFmpeg.",
        )

    extracted: List[ExtractedFrameInfo] = []
    for idx, fpath in enumerate(frame_files):
        img = cv2.imread(str(fpath))
        if img is None:
            continue
        height, width = img.shape[:2]
        rel_key = f"missions/{mission_id}/{media_id}/frames/{fpath.name}"
        extracted.append(
            ExtractedFrameInfo(
                frame_index=idx,
                timestamp_seconds=round(idx * interval_seconds, 3),
                width=int(width),
                height=int(height),
                mime_type="image/jpeg",
                storage_key=rel_key,
            )
        )
    return extracted


def extract_video_frames(
    media_id: str,
    request: FrameExtractionRequest,
    db: Session,
) -> FrameExtractionSummary:
    """Extract sampled frames from a video media record and persist frame manifest."""
    media = db.get(UploadedMedia, media_id)
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")

    if media.media_type != "video":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Frame extraction is only supported for video media.",
        )

    settings = get_settings()
    interval = (
        request.interval_seconds
        if request.interval_seconds is not None
        else settings.default_frame_interval_seconds
    )
    if interval <= 0.0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="interval_seconds must be greater than zero.",
        )

    if request.extractor == "ffmpeg" and not is_ffmpeg_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="FFmpeg is not installed or not available on system PATH.",
        )

    with _acquire_media_lock(media.id):
        frames_dir = get_frames_dir(media.mission_id, media.id)
        existing_frames = list(frames_dir.glob("frame_*.jpg")) if frames_dir.exists() else []
        if existing_frames and not request.overwrite:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Frames already exist for this media item. Pass overwrite=true to replace them.",
            )

        if existing_frames and request.overwrite:
            safe_remove_path(frames_dir)

        frames_dir.mkdir(parents=True, exist_ok=True)
        video_path = resolve_storage_path(media.file_path)

        use_ffmpeg = request.extractor == "ffmpeg" or (request.extractor == "auto" and is_ffmpeg_available())
        extractor_used = "ffmpeg" if use_ffmpeg else "opencv"

        try:
            if use_ffmpeg:
                frames = _extract_with_ffmpeg(video_path, frames_dir, media.mission_id, media.id, interval)
            else:
                frames = _extract_with_opencv(video_path, frames_dir, media.mission_id, media.id, interval)

            _manifest_path(frames_dir).write_text(
                json.dumps([f.model_dump() for f in frames], indent=2),
                encoding="utf-8",
            )
            media.sampled_frame_count = len(frames)

            # P2: If telemetry was already uploaded before frame extraction, associate locations now
            if media.telemetry_path:
                telemetry_file = resolve_storage_path(media.telemetry_path)
                if telemetry_file.exists():
                    parsed = parse_telemetry_file(telemetry_file)
                    associate_media_frames_with_telemetry(
                        media=media,
                        frames_info=frames,
                        telemetry_records=parsed.valid_records,
                        source_type=f"{parsed.format}_log",
                        db=db,
                    )

            db.commit()
            db.refresh(media)
        except Exception:
            db.rollback()
            safe_remove_path(frames_dir)
            raise

    return FrameExtractionSummary(
        media_id=media.id,
        interval_seconds=interval,
        extractor_used=extractor_used,
        extracted_frame_count=len(frames),
        frames=frames,
    )


def list_extracted_frames(media_id: str, db: Session) -> FrameListResponse:
    """List extracted frame metadata for a media item."""
    media = db.get(UploadedMedia, media_id)
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")

    frames_dir = get_frames_dir(media.mission_id, media.id)
    frames = _load_manifest(frames_dir)
    return FrameListResponse(
        media_id=media.id,
        extracted_frame_count=len(frames),
        frames=frames,
    )


def get_extracted_frame_path(media_id: str, frame_index: int, db: Session) -> Path:
    """Resolve and validate the filesystem path for a specific extracted frame."""
    if frame_index < 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Frame not found.")

    media = db.get(UploadedMedia, media_id)
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")

    frames_dir = get_frames_dir(media.mission_id, media.id)
    manifest_frames = _load_manifest(frames_dir)
    match = next((f for f in manifest_frames if f.frame_index == frame_index), None)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Frame index not found.")

    frame_path = resolve_storage_path(match.storage_key)
    if not frame_path.exists() or not frame_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Frame file not found.")
    return frame_path
