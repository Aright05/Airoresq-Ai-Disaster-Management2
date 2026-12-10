"""CLI script for single-image human detection."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.detection import DEFAULT_MODEL_PATH, DetectionConfig, process_image  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="AeroResQ AI — Detect visible humans in a drone image."
    )
    parser.add_argument("image", type=Path, help="Path to input image.")
    parser.add_argument(
        "--output-image",
        type=Path,
        default=None,
        help="Path for annotated output image (default: outputs/<stem>_detected.jpg).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Path for detection metadata JSON (default: outputs/<stem>_detections.json).",
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=DEFAULT_MODEL_PATH,
        help=f"Path to YOLO weights (default: {DEFAULT_MODEL_PATH}).",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.25,
        help="Confidence threshold in (0.0, 1.0] (default: 0.25).",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Device override (e.g., 'cuda:0' or 'cpu').",
    )
    return parser.parse_args()


def main() -> int:
    """Run image detection CLI."""
    args = parse_args()
    out_img = args.output_image or Path("outputs") / f"{args.image.stem}_detected.jpg"
    out_json = args.output_json or Path("outputs") / f"{args.image.stem}_detections.json"

    config = DetectionConfig(
        model_path=args.model,
        confidence_threshold=args.conf,
        device=args.device,
    )
    result = process_image(
        image_path=args.image,
        output_image_path=out_img,
        output_json_path=out_json,
        config=config,
    )
    print(f"Processed: {result['source_image']}")
    print(f"Device:    {result['device']}")
    print(f"Humans:    {result['human_count']}")
    print(f"Image out: {result['output_image']}")
    print(f"JSON out:  {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
