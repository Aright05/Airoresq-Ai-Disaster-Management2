"""Dataset and small-object statistics computation."""

from typing import Any, Dict, List

from aeroresq.dataset_inspection.annotation_parsers import AnnotationIssue, ParsedAnnotation
from aeroresq.dataset_inspection.config import SMALL_OBJECT_AREA_RATIO_THRESHOLD
from aeroresq.dataset_inspection.image_inspector import ImageInfo, find_duplicate_hashes


def compute_dataset_statistics(
    images: List[ImageInfo],
    annotations: List[ParsedAnnotation],
    issues: List[AnnotationIssue],
    missing_annotation_count: int,
    missing_image_count: int,
) -> Dict[str, Any]:
    """Compute image, resolution, class, and small-object statistics."""
    readable_images = [img for img in images if img.readable]
    unreadable_images = [img for img in images if not img.readable]

    widths = [img.width for img in readable_images if img.width is not None]
    heights = [img.height for img in readable_images if img.height is not None]

    resolution_dist: Dict[str, int] = {}
    split_counts: Dict[str, int] = {}
    for img in images:
        split_counts[img.split] = split_counts.get(img.split, 0) + 1
        if img.width and img.height:
            res_key = f"{img.width}x{img.height}"
            resolution_dist[res_key] = resolution_dist.get(res_key, 0) + 1

    class_counts: Dict[str, int] = {}
    potential_human_count = 0
    box_areas_px: List[float] = []
    relative_areas: List[float] = []
    small_object_count = 0

    images_by_ref = {img.relative_path: img for img in images}

    for ann in annotations:
        class_counts[ann.raw_class] = class_counts.get(ann.raw_class, 0) + 1
        if ann.is_potential_human:
            potential_human_count += 1

        w = max(0.0, ann.x2 - ann.x1)
        h = max(0.0, ann.y2 - ann.y1)
        area = w * h
        if not ann.is_normalized and area > 0:
            box_areas_px.append(area)
            img = images_by_ref.get(ann.image_ref)
            if img and img.width and img.height and img.width * img.height > 0:
                rel = area / float(img.width * img.height)
                relative_areas.append(rel)
                if rel < SMALL_OBJECT_AREA_RATIO_THRESHOLD:
                    small_object_count += 1

    dup_hashes = find_duplicate_hashes(images)
    duplicate_image_count = sum(len(paths) - 1 for paths in dup_hashes.values())

    invalid_issue_types = {
        "malformed_row",
        "malformed_xml",
        "negative_coordinates",
        "zero_or_invalid_box",
        "out_of_bounds_coordinates",
        "unknown_class",
    }
    invalid_annotation_count = sum(1 for iss in issues if iss.issue_type in invalid_issue_types)

    return {
        "total_image_count": len(images),
        "readable_image_count": len(readable_images),
        "unreadable_image_count": len(unreadable_images),
        "total_annotation_count": len(annotations),
        "count_by_class": class_counts,
        "potential_human_annotation_count": potential_human_count,
        "average_image_width": round(sum(widths) / len(widths), 2) if widths else None,
        "average_image_height": round(sum(heights) / len(heights), 2) if heights else None,
        "resolution_distribution": resolution_dist,
        "bbox_size_distribution_px": {
            "min_area": round(min(box_areas_px), 2) if box_areas_px else None,
            "max_area": round(max(box_areas_px), 2) if box_areas_px else None,
            "mean_area": round(sum(box_areas_px) / len(box_areas_px), 2) if box_areas_px else None,
        },
        "relative_bbox_area": {
            "min_ratio": round(min(relative_areas), 6) if relative_areas else None,
            "max_ratio": round(max(relative_areas), 6) if relative_areas else None,
            "mean_ratio": round(sum(relative_areas) / len(relative_areas), 6) if relative_areas else None,
            "small_object_count": small_object_count,
            "small_object_threshold": SMALL_OBJECT_AREA_RATIO_THRESHOLD,
        },
        "duplicate_image_count": duplicate_image_count,
        "invalid_annotation_count": invalid_annotation_count,
        "missing_annotation_count": missing_annotation_count,
        "missing_image_count": missing_image_count,
        "split_image_counts": split_counts,
    }
