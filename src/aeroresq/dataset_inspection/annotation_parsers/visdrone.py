"""VisDrone annotation parser (.txt)."""

from pathlib import Path

from aeroresq.dataset_inspection.annotation_parsers import (
    AnnotationIssue,
    FileParseOutcome,
    ParsedAnnotation,
)

VISDRONE_CATEGORIES = {
    0: "ignored_regions",
    1: "pedestrian",
    2: "people",
    3: "bicycle",
    4: "car",
    5: "van",
    6: "truck",
    7: "tricycle",
    8: "awning-tricycle",
    9: "bus",
    10: "motor",
    11: "others",
}
HUMAN_CATEGORY_IDS = {1, 2}


def parse_visdrone_txt(annotation_path: Path, image_ref: str, split: str = "unspecified") -> FileParseOutcome:
    """Parse VisDrone <left,top,width,height,score,category,truncation,occlusion> lines."""
    outcome = FileParseOutcome()
    text = annotation_path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        outcome.is_empty = True
        outcome.issues.append(
            AnnotationIssue(
                filename=annotation_path.name,
                line_number=None,
                issue_type="empty_annotation_file",
                reason="VisDrone annotation file is empty.",
            )
        )
        return outcome

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        parts = [p.strip() for p in stripped.rstrip(",").split(",")]
        if len(parts) != 8:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="malformed_row",
                    reason=f"Expected 8 VisDrone fields, found {len(parts)}.",
                )
            )
            continue

        try:
            left, top, width, height = float(parts[0]), float(parts[1]), float(parts[2]), float(parts[3])
            score = float(parts[4])
            category_id = int(parts[5])
            _truncation = int(parts[6])
            _occlusion = int(parts[7])
        except ValueError:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="malformed_row",
                    reason="Non-numeric value in VisDrone annotation row.",
                )
            )
            continue

        if category_id not in VISDRONE_CATEGORIES:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="unknown_class",
                    reason=f"Unknown VisDrone category ID {category_id}.",
                )
            )
            continue

        raw_class = VISDRONE_CATEGORIES[category_id]
        is_ignored = category_id == 0 or score == 0.0
        is_human = category_id in HUMAN_CATEGORY_IDS and not is_ignored

        if category_id == 0:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="ignored_region",
                    reason="VisDrone ignored region (category 0) recorded separately.",
                )
            )
        elif score == 0.0:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="zero_score_annotation",
                    reason="VisDrone zero-score annotation (score=0) flagged as ignored.",
                )
            )

        outcome.annotations.append(
            ParsedAnnotation(
                image_ref=image_ref,
                annotation_file=annotation_path.name,
                line_number=line_no,
                raw_class=raw_class,
                mapped_class="potential_human" if is_human else None,
                is_potential_human=is_human,
                x1=left,
                y1=top,
                x2=left + width,
                y2=top + height,
                score=score,
                is_ignored=is_ignored,
                split=split,
            )
        )

    return outcome
