"""SARD YOLO TXT annotation parser."""

from pathlib import Path
from typing import Dict, Optional

from aeroresq.dataset_inspection.annotation_parsers import (
    AnnotationIssue,
    FileParseOutcome,
    ParsedAnnotation,
)

DEFAULT_SARD_CLASSES: Dict[int, str] = {
    0: "human",
}


def parse_sard_yolo_txt(
    annotation_path: Path,
    image_ref: str,
    split: str = "unspecified",
    image_width: Optional[int] = None,
    image_height: Optional[int] = None,
    class_names: Optional[Dict[int, str]] = None,
) -> FileParseOutcome:
    """Parse YOLO TXT lines: <class_id x_center y_center width height>."""
    outcome = FileParseOutcome()
    text = annotation_path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        outcome.is_empty = True
        outcome.issues.append(
            AnnotationIssue(
                filename=annotation_path.name,
                line_number=None,
                issue_type="empty_annotation_file",
                reason="SARD YOLO TXT annotation file is empty.",
            )
        )
        return outcome

    classes = class_names or DEFAULT_SARD_CLASSES

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        parts = stripped.split()
        if len(parts) != 5:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="malformed_row",
                    reason=f"Expected 5 YOLO fields, found {len(parts)}.",
                )
            )
            continue

        try:
            class_id = int(parts[0])
            xc, yc, w, h = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
        except ValueError:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="malformed_row",
                    reason="Non-numeric value in YOLO TXT annotation.",
                )
            )
            continue

        if class_id not in classes:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="unknown_class",
                    reason=f"Unknown SARD class ID {class_id}.",
                )
            )
            raw_class = f"class_{class_id}"
            is_human = False
        else:
            raw_class = classes[class_id]
            is_human = True

        # Convert normalized coordinates to pixel space if image dimensions are available
        if image_width and image_height and image_width > 0 and image_height > 0:
            x1 = (xc - w / 2.0) * image_width
            y1 = (yc - h / 2.0) * image_height
            x2 = (xc + w / 2.0) * image_width
            y2 = (yc + h / 2.0) * image_height
            is_norm = False
        else:
            x1 = xc - w / 2.0
            y1 = yc - h / 2.0
            x2 = xc + w / 2.0
            y2 = yc + h / 2.0
            is_norm = True

        outcome.annotations.append(
            ParsedAnnotation(
                image_ref=image_ref,
                annotation_file=annotation_path.name,
                line_number=line_no,
                raw_class=raw_class,
                mapped_class="potential_human" if is_human else None,
                is_potential_human=is_human,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                is_normalized=is_norm,
                split=split,
            )
        )

    return outcome
