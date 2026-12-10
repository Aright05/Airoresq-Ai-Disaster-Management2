"""AeroResQ AI Human Detection Engine (Phase 1)."""

from src.detection.config import (
    DEFAULT_MODEL_PATH,
    PERSON_CLASS_ID,
    PERSON_CLASS_NAME,
    DetectionConfig,
)
from src.detection.detector import Detection, HumanDetector, resolve_device
from src.detection.image_pipeline import process_image, validate_image_path
from src.detection.video_pipeline import process_video, validate_video_path
from src.detection.visualizer import draw_detections

__all__ = [
    "DEFAULT_MODEL_PATH",
    "Detection",
    "DetectionConfig",
    "HumanDetector",
    "PERSON_CLASS_ID",
    "PERSON_CLASS_NAME",
    "draw_detections",
    "process_image",
    "process_video",
    "resolve_device",
    "validate_image_path",
    "validate_video_path",
]
