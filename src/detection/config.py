"""Configuration defaults and dataclasses for the AI Human Detection Engine."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "yolo11n.pt"

PERSON_CLASS_ID = 0
PERSON_CLASS_NAME = "person"

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


@dataclass(frozen=True)
class DetectionConfig:
    """Configuration for YOLO human detection and visualization."""

    model_path: str | Path = DEFAULT_MODEL_PATH
    confidence_threshold: float = 0.25
    device: str | None = None
    require_gpu: bool = False
    imgsz: int = 640
    box_color: tuple[int, int, int] = (50, 220, 100)  # BGR
