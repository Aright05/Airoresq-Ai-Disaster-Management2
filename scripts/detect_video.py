"""CLI script for frame-by-frame video human detection."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.detection import DEFAULT_MODEL_PATH, DetectionConfig, process_video  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="AeroResQ AI — Detect visible humans frame-by-frame in a video."
    )
    parser.add_argument("video", type=Path, help="Path to input video.")
    parser.add_argument(
        "--output-video",
        type=Path,
        default=None,
        help="Path for annotated output MP4 (default: outputs/<stem>_detected.mp4).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Path for video metadata JSON (default: outputs/<stem>_detections.json).",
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
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="Optional maximum number of frames to process.",
    )
    return parser.parse_args()


def main() -> int:
    """Run video detection CLI."""
    args = parse_args()
    out_vid = args.output_video or Path("outputs") / f"{args.video.stem}_detected.mp4"
    out_json = args.output_json or Path("outputs") / f"{args.video.stem}_detections.json"

    config = DetectionConfig(
        model_path=args.model,
        confidence_threshold=args.conf,
        device=args.device,
    )
    result = process_video(
        video_path=args.video,
        output_video_path=out_vid,
        output_json_path=out_json,
        config=config,
        max_frames=args.max_frames,
    )
    print(f"Processed:      {result['source_video']}")
    print(f"Device:         {result['device']}")
    print(f"Frames:         {result['frames_processed']} ({result['fps']} FPS)")
    print(f"Total detects:  {result['total_detections']}")
    print(f"Max in frame:   {result['max_humans_in_frame']}")
    print(f"Codec:          {result['codec_used']}")
    print(f"Video out:      {result['output_video']}")
    print(f"JSON out:       {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
