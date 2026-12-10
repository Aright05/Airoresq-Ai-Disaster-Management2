"""Memory-efficient video frame-by-frame human detection pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2

from src.detection.config import SUPPORTED_VIDEO_EXTENSIONS, DetectionConfig
from src.detection.detector import HumanDetector
from src.detection.visualizer import draw_detections


def validate_video_path(video_path: str | Path) -> Path:
    """Validate that the input video path exists and has a supported extension."""
    path = Path(video_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Video file not found: '{path}'")
    if path.suffix.lower() not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError(
            f"Unsupported video format '{path.suffix}'. "
            f"Supported: {sorted(SUPPORTED_VIDEO_EXTENSIONS)}"
        )
    return path


def _create_video_writer(
    output_path: Path, fps: float, width: int, height: int
) -> tuple[cv2.VideoWriter, str]:
    """Open an MP4 VideoWriter, preferring H.264-compatible codecs then mp4v."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    for codec in ("avc1", "H264", "mp4v"):
        fourcc = cv2.VideoWriter_fourcc(*codec)
        writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        if writer.isOpened():
            return writer, codec
        writer.release()
    raise RuntimeError(f"Unable to initialize VideoWriter for '{output_path}'")


def process_video(
    video_path: str | Path,
    output_video_path: str | Path,
    output_json_path: str | Path | None = None,
    detector: HumanDetector | None = None,
    config: DetectionConfig | None = None,
    max_frames: int | None = None,
) -> dict[str, Any]:
    """Process a video frame by frame, write annotated MP4, and return metadata."""
    src_path = validate_video_path(video_path)
    cap = cv2.VideoCapture(str(src_path))
    if not cap.isOpened():
        cap.release()
        raise ValueError(f"Failed to open video file: '{src_path}'")

    writer: cv2.VideoWriter | None = None
    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        raw_fps = float(cap.get(cv2.CAP_PROP_FPS))
        fps = raw_fps if raw_fps > 0.0 else 30.0

        if width <= 0 or height <= 0:
            raise ValueError(f"Invalid video dimensions ({width}x{height}) in '{src_path}'")

        ret, first_frame = cap.read()
        if not ret or first_frame is None or first_frame.size == 0:
            raise ValueError(f"Video contains no readable frames: '{src_path}'")

        active_detector = detector or HumanDetector(config=config)
        out_vid_path = Path(output_video_path)
        writer, codec_used = _create_video_writer(out_vid_path, fps, width, height)

        frame_records: list[dict[str, Any]] = []
        total_detections = 0
        max_humans_in_frame = 0
        frame_index = 0
        frame = first_frame

        while True:
            timestamp_seconds = round(frame_index / fps, 3)
            detections = active_detector.detect(frame)
            annotated = draw_detections(
                image=frame,
                detections=detections,
                frame_number=frame_index,
                timestamp_seconds=timestamp_seconds,
                box_color=active_detector.config.box_color,
            )
            writer.write(annotated)

            human_count = len(detections)
            total_detections += human_count
            max_humans_in_frame = max(max_humans_in_frame, human_count)
            frame_records.append(
                {
                    "frame_number": frame_index,
                    "timestamp_seconds": timestamp_seconds,
                    "human_count": human_count,
                    "detections": [det.to_dict() for det in detections],
                }
            )

            frame_index += 1
            if max_frames is not None and frame_index >= max_frames:
                break

            ret, frame = cap.read()
            if not ret or frame is None:
                break
    finally:
        cap.release()
        if writer is not None:
            writer.release()

    metadata: dict[str, Any] = {
        "source_video": str(src_path),
        "output_video": str(output_video_path),
        "video_width": width,
        "video_height": height,
        "fps": round(fps, 3),
        "frames_processed": frame_index,
        "duration_seconds": round(frame_index / fps, 3),
        "codec_used": codec_used,
        "device": active_detector.device,
        "model_path": str(active_detector.model_path),
        "confidence_threshold": active_detector.config.confidence_threshold,
        "total_detections": total_detections,
        "max_humans_in_frame": max_humans_in_frame,
        "frames": frame_records,
    }

    if output_json_path is not None:
        out_json = Path(output_json_path)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return metadata
