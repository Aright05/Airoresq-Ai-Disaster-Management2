"""Verify Python, PyTorch CUDA, GPU, OpenCV, and Ultralytics inference."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault(
    "YOLO_CONFIG_DIR", os.path.join(tempfile.gettempdir(), "Ultralytics")
)

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import PIL  # noqa: E402
import torch  # noqa: E402
import torchvision  # noqa: E402
import ultralytics  # noqa: E402

from src.detection import DEFAULT_MODEL_PATH, DetectionConfig, HumanDetector  # noqa: E402


def main() -> int:
    """Run environment and GPU inference checks."""
    print(f"Python:      {sys.version.split()[0]}")
    print(f"PyTorch:     {torch.__version__}")
    print(f"Torchvision: {torchvision.__version__}")
    print(f"CUDA avail:  {torch.cuda.is_available()}")
    print(f"CUDA ver:    {torch.version.cuda}")
    if torch.cuda.is_available():
        print(f"GPU device:  {torch.cuda.get_device_name(0)}")
    else:
        print("GPU device:  None (CUDA unavailable)")
    print(f"OpenCV:      {cv2.__version__}")
    print(f"NumPy:       {np.__version__}")
    print(f"Pillow:      {PIL.__version__}")
    print(f"Ultralytics: {ultralytics.__version__}")

    if not torch.cuda.is_available():
        print("ERROR: CUDA is not available. Diagnose GPU/PyTorch setup.", file=sys.stderr)
        return 1

    detector = HumanDetector(
        DetectionConfig(model_path=DEFAULT_MODEL_PATH, require_gpu=True)
    )
    sample = np.zeros((480, 640, 3), dtype=np.uint8)
    detections = detector.detect(sample)
    print(
        f"GPU inference test passed on {detector.device} "
        f"(model={detector.model_path.name}, detections={len(detections)})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
