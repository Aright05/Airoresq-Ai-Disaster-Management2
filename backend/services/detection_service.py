"""Service layer wrapping the Phase 1 Human Detection Engine for FastAPI."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
from fastapi import HTTPException, UploadFile, status
from starlette.concurrency import run_in_threadpool

from backend.config import BackendSettings, settings
from backend.schemas import (
    DetectionItem,
    FrameDetectionResponse,
    FrameResult,
    HealthResponse,
    ImageDetectionResponse,
    VideoDetectionResponse,
)
from src.detection import (
    DetectionConfig,
    HumanDetector,
    process_image,
    process_video,
)

_SAFE_FILE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+\.(jpg|jpeg|png|mp4|json)$")
_MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".mp4": "video/mp4",
    ".json": "application/json",
}

_detector_lock = threading.Lock()
_inference_lock = threading.Lock()
_detector_instance: HumanDetector | None = None
_ALLOWED_JPEG_EXTENSIONS = {".jpg", ".jpeg"}
_ALLOWED_JPEG_CONTENT_TYPES = {"", "image/jpeg", "image/jpg", "application/octet-stream"}


def get_detector(active_settings: BackendSettings | None = None) -> HumanDetector:
    """Return the singleton HumanDetector instance, loading it once on first use."""
    cfg = active_settings or settings
    global _detector_instance
    if _detector_instance is None:
        with _detector_lock:
            if _detector_instance is None:
                config = DetectionConfig(
                    model_path=cfg.model_path,
                    confidence_threshold=cfg.confidence_threshold,
                )
                _detector_instance = HumanDetector(config=config)
    return _detector_instance


def get_health_status(active_settings: BackendSettings | None = None) -> HealthResponse:
    """Return runtime health, CUDA availability, and singleton model status."""
    detector = get_detector(active_settings)
    cuda_available = torch.cuda.is_available()
    gpu_name = torch.cuda.get_device_name(0) if cuda_available else None
    return HealthResponse(
        status="ok",
        python_version=sys.version.split()[0],
        model_status="loaded",
        model_name=detector.model_path.name,
        device=detector.device,
        cuda_available=cuda_available,
        gpu_name=gpu_name,
    )


async def _save_upload_with_limit(
    upload: UploadFile,
    destination: Path,
    max_bytes: int,
) -> None:
    """Stream an UploadFile to disk while enforcing a strict byte limit."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    chunk_size = 1024 * 1024  # 1 MiB
    try:
        with destination.open("wb") as out_file:
            while True:
                chunk = await upload.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail=f"Uploaded file exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
                    )
                out_file.write(chunk)
        if total_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def _sanitize_metadata_file(
    json_path: Path,
    original_filename: str,
    output_filename: str,
    model_name: str,
) -> None:
    """Remove internal server paths from saved JSON metadata."""
    data: dict[str, Any] = json.loads(json_path.read_text(encoding="utf-8"))
    if "source_image" in data:
        data["source_image"] = original_filename
    if "output_image" in data:
        data["output_image"] = output_filename
    if "source_video" in data:
        data["source_video"] = original_filename
    if "output_video" in data:
        data["output_video"] = output_filename
    if "model_path" in data:
        data["model_path"] = model_name
    json_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _validate_video_constraints(video_path: Path, max_duration_seconds: float) -> None:
    """Verify OpenCV can open the video and that duration is within limits."""
    cap = cv2.VideoCapture(str(video_path))
    try:
        if not cap.isOpened():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded video could not be opened or uses an unsupported codec.",
            )
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
        if width <= 0 or height <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded video has invalid frame dimensions.",
            )
        if frame_count > 0 and (frame_count / fps) > max_duration_seconds:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"Video duration exceeds the {max_duration_seconds:.0f}s synchronous limit.",
            )
    finally:
        cap.release()


async def detect_uploaded_image(
    file: UploadFile,
    active_settings: BackendSettings | None = None,
) -> ImageDetectionResponse:
    """Validate, store, and run human detection on an uploaded image."""
    active_settings = active_settings or settings
    safe_name = Path(file.filename or "upload.jpg").name
    ext = Path(safe_name).suffix.lower()
    if ext not in active_settings.allowed_image_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image extension '{ext}'.",
        )

    file_id = uuid.uuid4().hex
    temp_input = active_settings.upload_dir / f"{file_id}{ext}"
    out_img_name = f"{file_id}_annotated.jpg"
    out_json_name = f"{file_id}_metadata.json"
    out_img_path = active_settings.output_dir / out_img_name
    out_json_path = active_settings.output_dir / out_json_name

    start_time = time.perf_counter()
    await _save_upload_with_limit(
        file, temp_input, active_settings.max_image_size_bytes
    )

    try:
        detector = get_detector(active_settings)
        meta = process_image(
            image_path=temp_input,
            output_image_path=out_img_path,
            output_json_path=out_json_path,
            detector=detector,
        )
        _sanitize_metadata_file(
            out_json_path, safe_name, out_img_name, detector.model_path.name
        )
    except ValueError as exc:
        out_img_path.unlink(missing_ok=True)
        out_json_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image content: {exc}",
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        out_img_path.unlink(missing_ok=True)
        out_json_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image inference failed due to an internal processing error.",
        ) from exc
    finally:
        temp_input.unlink(missing_ok=True)

    elapsed = round(time.perf_counter() - start_time, 4)
    return ImageDetectionResponse(
        status="success",
        filename=safe_name,
        total_humans=meta["human_count"],
        detections=[DetectionItem(**d) for d in meta["detections"]],
        annotated_image_url=f"/api/outputs/{out_img_name}",
        metadata_url=f"/api/outputs/{out_json_name}",
        processing_time_seconds=elapsed,
    )


async def detect_uploaded_video(
    file: UploadFile,
    active_settings: BackendSettings | None = None,
) -> VideoDetectionResponse:
    """Validate, store, and run frame-by-frame human detection on an uploaded video."""
    active_settings = active_settings or settings
    safe_name = Path(file.filename or "upload.mp4").name
    ext = Path(safe_name).suffix.lower()
    if ext not in active_settings.allowed_video_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video extension '{ext}'.",
        )

    file_id = uuid.uuid4().hex
    temp_input = active_settings.upload_dir / f"{file_id}{ext}"
    out_vid_name = f"{file_id}_annotated.mp4"
    out_json_name = f"{file_id}_metadata.json"
    out_vid_path = active_settings.output_dir / out_vid_name
    out_json_path = active_settings.output_dir / out_json_name

    start_time = time.perf_counter()
    await _save_upload_with_limit(
        file, temp_input, active_settings.max_video_size_bytes
    )

    try:
        _validate_video_constraints(
            temp_input, active_settings.max_video_duration_seconds
        )
        detector = get_detector(active_settings)
        meta = process_video(
            video_path=temp_input,
            output_video_path=out_vid_path,
            output_json_path=out_json_path,
            detector=detector,
        )
        _sanitize_metadata_file(
            out_json_path, safe_name, out_vid_name, detector.model_path.name
        )
    except HTTPException:
        out_vid_path.unlink(missing_ok=True)
        out_json_path.unlink(missing_ok=True)
        raise
    except ValueError as exc:
        out_vid_path.unlink(missing_ok=True)
        out_json_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid video content: {exc}",
        ) from exc
    except Exception as exc:
        out_vid_path.unlink(missing_ok=True)
        out_json_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Video inference failed due to an internal processing error.",
        ) from exc
    finally:
        temp_input.unlink(missing_ok=True)

    total_frames = meta["frames_processed"]
    total_detections = meta["total_detections"]
    avg_humans = round(total_detections / total_frames, 3) if total_frames > 0 else 0.0
    elapsed = round(time.perf_counter() - start_time, 4)

    return VideoDetectionResponse(
        status="success",
        filename=safe_name,
        total_frames=total_frames,
        total_detections=total_detections,
        max_humans_per_frame=meta["max_humans_in_frame"],
        average_humans_per_frame=avg_humans,
        frame_results=[FrameResult(**f) for f in meta["frames"]],
        annotated_video_url=f"/api/outputs/{out_vid_name}",
        metadata_url=f"/api/outputs/{out_json_name}",
        processing_time_seconds=elapsed,
    )


def resolve_output_file(
    file_id: str,
    active_settings: BackendSettings | None = None,
) -> tuple[Path, str]:
    """Resolve a safe output file identifier inside the configured output directory."""
    active_settings = active_settings or settings
    if not _SAFE_FILE_ID_RE.match(file_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid output file identifier.",
        )

    output_root = active_settings.output_dir.resolve()
    target = (output_root / file_id).resolve()
    if not target.is_relative_to(output_root):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid output file path.",
        )
    if not target.exists() or not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested output file was not found.",
        )

    media_type = _MEDIA_TYPES.get(target.suffix.lower(), "application/octet-stream")
    return target, media_type


def _infer_frame_sync(
    frame: np.ndarray,
    detector: HumanDetector,
) -> tuple[list[DetectionItem], float]:
    """Run thread-safe synchronous YOLO inference on an in-memory BGR frame."""
    with _inference_lock:
        t0 = time.perf_counter()
        detections = detector.detect(frame)
        inference_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    items = [DetectionItem(**det.to_dict()) for det in detections]
    return items, inference_ms


async def detect_frame_bytes(
    file: UploadFile,
    active_settings: BackendSettings | None = None,
) -> FrameDetectionResponse:
    """Decode an uploaded JPEG frame in memory and return detections without disk I/O."""
    active_settings = active_settings or settings

    ext = Path(file.filename or "frame.jpg").suffix.lower()
    if ext and ext not in _ALLOWED_JPEG_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported frame extension '{ext}'. Only JPEG (.jpg, .jpeg) is accepted.",
        )

    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type not in _ALLOWED_JPEG_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported frame content type '{content_type}'. Expected image/jpeg.",
        )

    raw_bytes = await file.read(active_settings.max_frame_size_bytes + 1)
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded frame is empty.",
        )
    if len(raw_bytes) > active_settings.max_frame_size_bytes:
        max_mb = active_settings.max_frame_size_bytes / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Uploaded frame exceeds maximum allowed size of {max_mb:.1f} MB.",
        )

    buffer = np.frombuffer(raw_bytes, dtype=np.uint8)
    frame = await run_in_threadpool(cv2.imdecode, buffer, cv2.IMREAD_COLOR)
    if frame is None or frame.size == 0 or frame.ndim != 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JPEG frame data.",
        )

    height, width = frame.shape[:2]
    try:
        detector = get_detector(active_settings)
        items, inference_ms = await run_in_threadpool(_infer_frame_sync, frame, detector)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Frame inference failed due to an internal processing error.",
        ) from exc

    return FrameDetectionResponse(
        status="success",
        frame_width=int(width),
        frame_height=int(height),
        human_count=len(items),
        detections=items,
        inference_time_ms=inference_ms,
    )
