"""YOLO-based human detector restricted to COCO person class (ID 0)."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch

# Ensure Ultralytics writes settings to a user-writable temp directory.
os.environ.setdefault(
    "YOLO_CONFIG_DIR", os.path.join(tempfile.gettempdir(), "Ultralytics")
)

from ultralytics import YOLO  # noqa: E402

from src.detection.config import (  # noqa: E402
    PERSON_CLASS_ID,
    PERSON_CLASS_NAME,
    DetectionConfig,
)


@dataclass(frozen=True)
class Detection:
    """Structured single-person detection result."""

    class_name: str
    confidence: float
    bbox_xyxy: list[float]

    def to_dict(self) -> dict[str, Any]:
        """Serialize detection to a JSON-compatible dictionary."""
        return {
            "class_name": self.class_name,
            "confidence": round(float(self.confidence), 4),
            "bbox_xyxy": [round(float(v), 2) for v in self.bbox_xyxy],
        }


def resolve_device(requested_device: str | None, require_gpu: bool = False) -> str:
    """Select the execution device, preferring CUDA GPU when available."""
    cuda_available = torch.cuda.is_available()
    if requested_device is not None:
        if requested_device.startswith("cuda") and not cuda_available:
            raise RuntimeError("CUDA device requested, but torch.cuda.is_available() is False.")
        return requested_device

    if cuda_available:
        return "cuda:0"
    if require_gpu:
        raise RuntimeError("GPU execution required, but no CUDA device is available.")
    return "cpu"


class HumanDetector:
    """Wrapper around Ultralytics YOLO for person-only detection."""

    def __init__(self, config: DetectionConfig | None = None) -> None:
        self.config = config or DetectionConfig()
        if not 0.0 < self.config.confidence_threshold <= 1.0:
            raise ValueError("confidence_threshold must be in (0.0, 1.0].")

        self.device = resolve_device(
            self.config.device, require_gpu=self.config.require_gpu
        )
        self.model_path = Path(self.config.model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"YOLO weights not found at '{self.model_path}'. "
                "Download pretrained yolo11n.pt into the models/ directory."
            )

        self.model = YOLO(str(self.model_path))
        self.model.to(self.device)

    def detect(
        self,
        image: np.ndarray,
        confidence_threshold: float | None = None,
    ) -> list[Detection]:
        """Run person-only detection on a BGR OpenCV image array."""
        if not isinstance(image, np.ndarray) or image.size == 0 or image.ndim != 3:
            raise ValueError("Input image must be a non-empty 3-channel numpy.ndarray.")

        conf = (
            self.config.confidence_threshold
            if confidence_threshold is None
            else confidence_threshold
        )
        if not 0.0 < conf <= 1.0:
            raise ValueError("confidence_threshold must be in (0.0, 1.0].")

        results = self.model.predict(
            source=image,
            conf=conf,
            classes=[PERSON_CLASS_ID],
            device=self.device,
            imgsz=self.config.imgsz,
            verbose=False,
        )
        if not results:
            return []

        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            return []

        detections: list[Detection] = []
        xyxy_list = boxes.xyxy.detach().cpu().tolist()
        conf_list = boxes.conf.detach().cpu().tolist()
        cls_list = boxes.cls.detach().cpu().tolist()

        for bbox, score, cls_id in zip(xyxy_list, conf_list, cls_list):
            if int(cls_id) != PERSON_CLASS_ID:
                continue
            detections.append(
                Detection(
                    class_name=PERSON_CLASS_NAME,
                    confidence=float(score),
                    bbox_xyxy=[float(coord) for coord in bbox],
                )
            )
        return detections
