"""Image-based human detection pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2

from src.detection.config import SUPPORTED_IMAGE_EXTENSIONS, DetectionConfig
from src.detection.detector import HumanDetector
from src.detection.visualizer import draw_detections


def validate_image_path(image_path: str | Path) -> Path:
    """Validate that the input image path exists and has a supported extension."""
    path = Path(image_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Image file not found: '{path}'")
    if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported image format '{path.suffix}'. "
            f"Supported: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
        )
    return path


def process_image(
    image_path: str | Path,
    output_image_path: str | Path,
    output_json_path: str | Path | None = None,
    detector: HumanDetector | None = None,
    config: DetectionConfig | None = None,
) -> dict[str, Any]:
    """Run human detection on an image, save annotated output, and return metadata."""
    src_path = validate_image_path(image_path)
    image = cv2.imread(str(src_path))
    if image is None or image.size == 0:
        raise ValueError(f"Failed to decode image file: '{src_path}'")

    active_detector = detector or HumanDetector(config=config)
    detections = active_detector.detect(image)
    annotated = draw_detections(
        image=image,
        detections=detections,
        box_color=active_detector.config.box_color,
    )

    out_img_path = Path(output_image_path)
    out_img_path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out_img_path), annotated):
        raise RuntimeError(f"Failed to write annotated image to '{out_img_path}'")

    height, width = image.shape[:2]
    metadata: dict[str, Any] = {
        "source_image": str(src_path),
        "output_image": str(out_img_path),
        "image_width": int(width),
        "image_height": int(height),
        "device": active_detector.device,
        "model_path": str(active_detector.model_path),
        "confidence_threshold": active_detector.config.confidence_threshold,
        "human_count": len(detections),
        "detections": [det.to_dict() for det in detections],
    }

    if output_json_path is not None:
        out_json = Path(output_json_path)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return metadata
