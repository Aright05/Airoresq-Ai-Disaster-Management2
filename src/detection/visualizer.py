"""Visualization utilities for rendering bounding boxes, labels, and counts."""

from __future__ import annotations

import cv2
import numpy as np

from src.detection.detector import Detection


def _format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS.ss."""
    total_cs = int(round(max(seconds, 0.0) * 100))
    cs = total_cs % 100
    total_s = total_cs // 100
    hrs = total_s // 3600
    mins = (total_s % 3600) // 60
    secs = total_s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d}.{cs:02d}"


def draw_detections(
    image: np.ndarray,
    detections: list[Detection],
    frame_number: int | None = None,
    timestamp_seconds: float | None = None,
    box_color: tuple[int, int, int] = (50, 220, 100),
) -> np.ndarray:
    """Return a copy of image annotated with bounding boxes, labels, and HUD count."""
    if not isinstance(image, np.ndarray) or image.size == 0 or image.ndim != 3:
        raise ValueError("Input image must be a non-empty 3-channel numpy.ndarray.")

    annotated = image.copy()
    height, width = annotated.shape[:2]
    thickness = max(2, min(width, height) // 320)
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = max(0.5, min(width, height) / 1000.0)

    for det in detections:
        x1, y1, x2, y2 = [int(round(v)) for v in det.bbox_xyxy]
        x1 = max(0, min(x1, width - 1))
        y1 = max(0, min(y1, height - 1))
        x2 = max(0, min(x2, width - 1))
        y2 = max(0, min(y2, height - 1))

        cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, thickness)

        label = f"{det.class_name} {det.confidence:.2f}"
        (text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, 1)
        label_y_top = max(0, y1 - text_h - baseline - 6)
        label_y_bot = label_y_top + text_h + baseline + 6
        label_x_right = min(width - 1, x1 + text_w + 8)

        cv2.rectangle(
            annotated, (x1, label_y_top), (label_x_right, label_y_bot), box_color, -1
        )
        cv2.putText(
            annotated,
            label,
            (x1 + 4, label_y_bot - baseline - 2),
            font,
            font_scale,
            (15, 15, 15),
            1,
            cv2.LINE_AA,
        )

    hud_lines = [
        "AIRORESq | HUMAN DETECTION",
        f"People detected: {len(detections)}",
    ]
    if frame_number is not None:
        time_str = (
            _format_timestamp(timestamp_seconds)
            if timestamp_seconds is not None
            else "N/A"
        )
        hud_lines.append(f"Frame: {frame_number:06d} | Time: {time_str}")

    hud_scale = max(0.55, font_scale)
    line_heights = [
        cv2.getTextSize(line, font, hud_scale, 2)[0][1] for line in hud_lines
    ]
    max_line_w = max(
        cv2.getTextSize(line, font, hud_scale, 2)[0][0] for line in hud_lines
    )
    pad = 10
    line_gap = 8
    box_w = min(width - 20, max_line_w + pad * 2)
    box_h = sum(line_heights) + line_gap * (len(hud_lines) - 1) + pad * 2

    overlay = annotated.copy()
    cv2.rectangle(overlay, (10, 10), (10 + box_w, 10 + box_h), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.68, annotated, 0.32, 0, annotated)

    y_cursor = 10 + pad
    for idx, line in enumerate(hud_lines):
        y_cursor += line_heights[idx]
        text_color = (0, 220, 255) if idx == 0 else (255, 255, 255)
        cv2.putText(
            annotated,
            line,
            (10 + pad, y_cursor),
            font,
            hud_scale,
            text_color,
            2,
            cv2.LINE_AA,
        )
        y_cursor += line_gap

    return annotated
