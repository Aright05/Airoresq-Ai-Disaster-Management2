"""Image and video metadata extraction using Pillow, OpenCV, and FFprobe."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError

from app.services.exif_service import ExifExtractionResult, extract_exif_metadata
from app.utils.ffmpeg_utils import probe_video_with_ffprobe


@dataclass(frozen=True)
class MediaMetadata:
    """Extracted technical and EXIF metadata for an uploaded image or video."""

    width: Optional[int]
    height: Optional[int]
    duration_seconds: Optional[float]
    fps: Optional[float]
    total_frames: Optional[int]
    video_codec: Optional[str]
    camera_info: Optional[str]
    exif_timestamp: Optional[datetime]
    exif_gps: Optional[ExifExtractionResult]


def _decode_fourcc(fourcc_float: float) -> Optional[str]:
    """Decode OpenCV integer FOURCC code into a readable codec string."""
    try:
        code = int(fourcc_float)
        if code <= 0:
            return None
        chars = [chr((code >> (8 * i)) & 0xFF) for i in range(4)]
        codec = "".join(c for c in chars if c.isprintable()).strip()
        return codec or None
    except (TypeError, ValueError):
        return None


def extract_image_metadata(image_path: Path) -> MediaMetadata:
    """Validate image integrity and extract dimensions + EXIF metadata."""
    try:
        with Image.open(image_path) as img:
            img.verify()
        with Image.open(image_path) as img:
            width, height = img.size
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is corrupted or unreadable.",
        ) from exc

    exif_result = extract_exif_metadata(image_path)
    return MediaMetadata(
        width=width,
        height=height,
        duration_seconds=None,
        fps=None,
        total_frames=1,
        video_codec=None,
        camera_info=exif_result.camera_info,
        exif_timestamp=exif_result.exif_timestamp,
        exif_gps=exif_result,
    )


def extract_video_metadata(video_path: Path) -> MediaMetadata:
    """Validate video readability and extract stream metadata via OpenCV and FFprobe."""
    ffprobe_meta = probe_video_with_ffprobe(video_path)

    cap = cv2.VideoCapture(str(video_path))
    try:
        if not cap.isOpened():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded video file is corrupted or cannot be opened.",
            )
        cv_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0) or None
        cv_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0) or None
        cv_fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0) or None
        cv_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) or None
        cv_codec = _decode_fourcc(cap.get(cv2.CAP_PROP_FOURCC))
    finally:
        cap.release()

    width = ffprobe_meta.get("width") or cv_width
    height = ffprobe_meta.get("height") or cv_height
    fps = ffprobe_meta.get("fps") or (round(cv_fps, 4) if cv_fps else None)
    total_frames = ffprobe_meta.get("total_frames") or cv_frames
    duration = ffprobe_meta.get("duration_seconds")
    if duration is None and fps and total_frames and fps > 0:
        duration = round(total_frames / fps, 3)

    if width is None or height is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded video has no readable video stream.",
        )

    return MediaMetadata(
        width=width,
        height=height,
        duration_seconds=round(duration, 3) if duration is not None else None,
        fps=fps,
        total_frames=total_frames,
        video_codec=ffprobe_meta.get("video_codec") or cv_codec,
        camera_info=None,
        exif_timestamp=None,
        exif_gps=None,
    )


def extract_media_metadata(file_path: Path, media_type: str) -> MediaMetadata:
    """Dispatch metadata extraction based on validated media type."""
    if media_type == "image":
        return extract_image_metadata(file_path)
    return extract_video_metadata(file_path)
