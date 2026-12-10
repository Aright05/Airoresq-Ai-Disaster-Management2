"""Configuration settings for the AeroResQ AI FastAPI backend."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from src.detection.config import (
    DEFAULT_MODEL_PATH,
    PROJECT_ROOT,
    SUPPORTED_IMAGE_EXTENSIONS,
    SUPPORTED_VIDEO_EXTENSIONS,
)


@dataclass(frozen=True)
class BackendSettings:
    """Runtime settings for upload limits, storage, and CORS."""

    app_title: str = "AeroResQ AI — Human Detection API"
    app_version: str = "1.0.0"
    model_path: Path = DEFAULT_MODEL_PATH
    confidence_threshold: float = 0.25
    upload_dir: Path = PROJECT_ROOT / "uploads"
    output_dir: Path = PROJECT_ROOT / "outputs" / "api"
    max_image_size_bytes: int = int(
        os.getenv("AIRORESQ_MAX_IMAGE_BYTES", str(15 * 1024 * 1024))
    )
    max_video_size_bytes: int = int(
        os.getenv("AIRORESQ_MAX_VIDEO_BYTES", str(100 * 1024 * 1024))
    )
    max_frame_size_bytes: int = int(
        os.getenv("AIRORESQ_MAX_FRAME_BYTES", str(5 * 1024 * 1024))
    )
    max_video_duration_seconds: float = float(
        os.getenv("AIRORESQ_MAX_VIDEO_SECONDS", "120.0")
    )
    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    )
    allowed_image_extensions: frozenset[str] = field(
        default_factory=lambda: frozenset(SUPPORTED_IMAGE_EXTENSIONS)
    )
    allowed_video_extensions: frozenset[str] = field(
        default_factory=lambda: frozenset(SUPPORTED_VIDEO_EXTENSIONS)
    )


settings = BackendSettings()
