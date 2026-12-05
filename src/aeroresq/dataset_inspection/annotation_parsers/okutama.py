"""Okutama-Action annotation parser (.txt / .csv)."""

from pathlib import Path

from aeroresq.dataset_inspection.annotation_parsers import (
    AnnotationIssue,
    FileParseOutcome,
    ParsedAnnotation,
)

OKUTAMA_ACTION_CLASSES = {
    "reading",
    "drinking",
    "calling",
    "pushing",
    "carrying",
    "reaching",
    "hitting",
    "kicking",
    "running",
    "walking",
    "standing",
    "sitting",
    "person",
}


def parse_okutama_file(annotation_path: Path, image_ref: str, split: str = "unspecified") -> FileParseOutcome:
    """Parse Okutama-Action lines: Track_ID Xmin Ymin Xmax Ymax Frame_ID ... Action_Label(s)."""
    outcome = FileParseOutcome()
    text = annotation_path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        outcome.is_empty = True
        outcome.issues.append(
            AnnotationIssue(
                filename=annotation_path.name,
                line_number=None,
                issue_type="empty_annotation_file",
                reason="Okutama-Action annotation file is empty.",
            )
        )
        return outcome

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        sep = "," if "," in stripped else None
        parts = [p.strip().strip('"').strip("'") for p in stripped.split(sep)]

        # Skip header row if present
        if line_no == 1 and any(h in parts[0].lower() for h in ("track", "frame")):
            continue

        if len(parts) < 7:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="malformed_row",
                    reason=f"Expected at least 7 Okutama fields, found {len(parts)}.",
                )
            )
            continue

        # Support standard VATIC order: Track_ID Xmin Ymin Xmax Ymax Frame_ID ... [Action]
        track_id = parts[0]
        if not track_id or track_id.lower() in {"none", "null", "na", "-1"}:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="missing_track_id",
                    reason="Missing or invalid Track_ID in Okutama video annotation.",
                )
            )
            track_id_val = None
        else:
            track_id_val = track_id

        try:
            x1, y1, x2, y2 = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
            frame_id = int(parts[5])
        except ValueError:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="malformed_row",
                    reason="Invalid bounding box or Frame_ID in Okutama annotation.",
                )
            )
            continue

        if frame_id < 0:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="invalid_frame_reference",
                    reason=f"Negative Frame_ID {frame_id}.",
                )
            )

        action_tokens = [tok.lower() for tok in parts[6:] if tok and not tok.isdigit()]
        raw_class = ",".join(action_tokens) if action_tokens else "unknown"
        if not action_tokens or any(tok not in OKUTAMA_ACTION_CLASSES for tok in action_tokens):
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=line_no,
                    issue_type="unknown_class",
                    reason=f"Unknown Okutama action label '{raw_class}'.",
                )
            )
            is_human = False
        else:
            is_human = True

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
                frame_id=frame_id,
                track_id=track_id_val,
                split=split,
            )
        )

    return outcome
