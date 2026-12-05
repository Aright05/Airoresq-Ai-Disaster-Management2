"""HERIDAL Pascal VOC XML annotation parser."""

from pathlib import Path
import xml.etree.ElementTree as ET

from aeroresq.dataset_inspection.annotation_parsers import (
    AnnotationIssue,
    FileParseOutcome,
    ParsedAnnotation,
)

HERIDAL_HUMAN_LABELS = {"person", "human", "pedestrian"}


def parse_heridal_xml(annotation_path: Path, image_ref: str, split: str = "unspecified") -> FileParseOutcome:
    """Parse Pascal VOC XML annotations used in HERIDAL distributions."""
    outcome = FileParseOutcome()
    text = annotation_path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        outcome.is_empty = True
        outcome.issues.append(
            AnnotationIssue(
                filename=annotation_path.name,
                line_number=None,
                issue_type="empty_annotation_file",
                reason="HERIDAL XML annotation file is empty.",
            )
        )
        return outcome

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        outcome.issues.append(
            AnnotationIssue(
                filename=annotation_path.name,
                line_number=None,
                issue_type="malformed_xml",
                reason=f"Invalid or truncated Pascal VOC XML: {exc}",
            )
        )
        return outcome

    fn_el = root.find("filename")
    if fn_el is not None and fn_el.text:
        outcome.declared_image_filename = fn_el.text.strip()

    size_el = root.find("size")
    if size_el is not None:
        w_el = size_el.find("width")
        h_el = size_el.find("height")
        try:
            if w_el is not None and w_el.text:
                outcome.declared_width = int(float(w_el.text))
            if h_el is not None and h_el.text:
                outcome.declared_height = int(float(h_el.text))
        except ValueError:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=None,
                    issue_type="malformed_xml",
                    reason="Non-numeric image <size> in Pascal VOC XML.",
                )
            )

    objects = root.findall("object")
    if not objects:
        outcome.is_empty = True
        outcome.issues.append(
            AnnotationIssue(
                filename=annotation_path.name,
                line_number=None,
                issue_type="empty_annotation_file",
                reason="Pascal VOC XML contains zero <object> elements.",
            )
        )
        return outcome

    for obj_idx, obj in enumerate(objects, start=1):
        name_el = obj.find("name")
        raw_class = name_el.text.strip() if name_el is not None and name_el.text else ""
        if not raw_class:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=obj_idx,
                    issue_type="unknown_class",
                    reason="Missing <name> in Pascal VOC <object>.",
                )
            )
            continue

        bndbox = obj.find("bndbox")
        if bndbox is None:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=obj_idx,
                    issue_type="malformed_row",
                    reason="Missing <bndbox> in Pascal VOC <object>.",
                )
            )
            continue

        try:
            x1 = float(bndbox.findtext("xmin", default=""))
            y1 = float(bndbox.findtext("ymin", default=""))
            x2 = float(bndbox.findtext("xmax", default=""))
            y2 = float(bndbox.findtext("ymax", default=""))
        except ValueError:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=obj_idx,
                    issue_type="malformed_row",
                    reason="Non-numeric <bndbox> coordinates in Pascal VOC XML.",
                )
            )
            continue

        is_human = raw_class.lower() in HERIDAL_HUMAN_LABELS
        if not is_human:
            outcome.issues.append(
                AnnotationIssue(
                    filename=annotation_path.name,
                    line_number=obj_idx,
                    issue_type="unknown_class",
                    reason=f"Unexpected HERIDAL class '{raw_class}'.",
                )
            )

        outcome.annotations.append(
            ParsedAnnotation(
                image_ref=image_ref,
                annotation_file=annotation_path.name,
                line_number=obj_idx,
                raw_class=raw_class,
                mapped_class="potential_human" if is_human else None,
                is_potential_human=is_human,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                split=split,
            )
        )

    return outcome
