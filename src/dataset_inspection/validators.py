"""Annotation and dataset quality validators (non-destructive)."""

from typing import Dict, List, Set, Tuple

from aeroresq.dataset_inspection.annotation_parsers import AnnotationIssue, ParsedAnnotation
from aeroresq.dataset_inspection.image_inspector import ImageInfo


def validate_annotations_against_images(
    annotations: List[ParsedAnnotation],
    images_by_ref: Dict[str, ImageInfo],
    existing_issues: List[AnnotationIssue],
) -> List[AnnotationIssue]:
    """Run geometry, boundary, duplicate, and cross-split overlap checks."""
    issues = list(existing_issues)
    seen_records: Set[Tuple[str, str, float, float, float, float]] = set()

    for ann in annotations:
        # 1. Negative coordinates
        if ann.x1 < 0 or ann.y1 < 0 or ann.x2 < 0 or ann.y2 < 0:
            issues.append(
                AnnotationIssue(
                    filename=ann.annotation_file,
                    line_number=ann.line_number,
                    issue_type="negative_coordinates",
                    reason=f"Negative bbox coordinate(s): ({ann.x1}, {ann.y1}, {ann.x2}, {ann.y2}).",
                    recommended_repair="Clamp coordinates to >= 0 only after manual verification.",
                )
            )

        # 2. Zero-width, zero-height, or inverted bbox
        width = ann.x2 - ann.x1
        height = ann.y2 - ann.y1
        if width <= 0 or height <= 0:
            issues.append(
                AnnotationIssue(
                    filename=ann.annotation_file,
                    line_number=ann.line_number,
                    issue_type="zero_or_invalid_box",
                    reason=f"Non-positive bbox dimensions width={width:.2f}, height={height:.2f}.",
                )
            )

        # 3. Coordinates exceeding image boundaries (or [0,1] if normalized)
        img = images_by_ref.get(ann.image_ref)
        if ann.is_normalized:
            if ann.x1 < 0 or ann.y1 < 0 or ann.x2 > 1.0001 or ann.y2 > 1.0001:
                issues.append(
                    AnnotationIssue(
                        filename=ann.annotation_file,
                        line_number=ann.line_number,
                        issue_type="out_of_bounds_coordinates",
                        reason="Normalized YOLO coordinates exceed [0, 1] range.",
                    )
                )
        elif img and img.width and img.height:
            if ann.x2 > img.width or ann.y2 > img.height:
                issues.append(
                    AnnotationIssue(
                        filename=ann.annotation_file,
                        line_number=ann.line_number,
                        issue_type="out_of_bounds_coordinates",
                        reason=(
                            f"Bbox ({ann.x2:.1f}, {ann.y2:.1f}) exceeds image bounds "
                            f"({img.width}x{img.height})."
                        ),
                        recommended_repair="Clip box to image width/height only after review.",
                    )
                )

        # 4. Duplicate annotation records
        key = (
            ann.image_ref,
            ann.raw_class,
            round(ann.x1, 3),
            round(ann.y1, 3),
            round(ann.x2, 3),
            round(ann.y2, 3),
        )
        if key in seen_records:
            issues.append(
                AnnotationIssue(
                    filename=ann.annotation_file,
                    line_number=ann.line_number,
                    issue_type="duplicate_annotation",
                    reason=f"Duplicate annotation for '{ann.raw_class}' on {ann.image_ref}.",
                )
            )
        else:
            seen_records.add(key)

    return issues


def detect_cross_split_overlap(images: List[ImageInfo]) -> List[AnnotationIssue]:
    """Detect identical SHA-256 images appearing across different splits (train/val/test leakage)."""
    hash_to_splits: Dict[str, Set[str]] = {}
    hash_to_paths: Dict[str, List[str]] = {}
    for img in images:
        if img.sha256:
            hash_to_splits.setdefault(img.sha256, set()).add(img.split)
            hash_to_paths.setdefault(img.sha256, []).append(img.relative_path)

    overlap_issues: List[AnnotationIssue] = []
    for sha, splits in hash_to_splits.items():
        if len(splits) > 1:
            paths = ", ".join(hash_to_paths[sha])
            overlap_issues.append(
                AnnotationIssue(
                    filename=paths,
                    line_number=None,
                    issue_type="split_overlap_leakage",
                    reason=f"Identical SHA-256 ({sha[:12]}...) found across splits: {sorted(splits)}.",
                )
            )
    return overlap_issues
