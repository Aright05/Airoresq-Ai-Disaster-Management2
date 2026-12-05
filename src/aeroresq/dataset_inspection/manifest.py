"""Dataset discovery and inspection manifest orchestration."""

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from aeroresq.dataset_inspection.annotation_parsers import (
    AnnotationIssue,
    ParsedAnnotation,
    parse_annotation_file,
)
from aeroresq.dataset_inspection.config import SUPPORTED_DATASETS, SUPPORTED_IMAGE_EXTENSIONS
from aeroresq.dataset_inspection.image_inspector import ImageInfo, inspect_image
from aeroresq.dataset_inspection.metadata import load_dataset_metadata
from aeroresq.dataset_inspection.statistics import compute_dataset_statistics
from aeroresq.dataset_inspection.validators import (
    detect_cross_split_overlap,
    validate_annotations_against_images,
)


def _discover_splits(dataset_dir: Path) -> List[Tuple[str, Path]]:
    """Discover official train/val/test split subdirectories or treat root as unspecified."""
    split_names = ("train", "val", "valid", "test")
    found: List[Tuple[str, Path]] = []
    for name in split_names:
        sub = dataset_dir / name
        if sub.is_dir():
            found.append(("val" if name == "valid" else name, sub))
    return found if found else [("unspecified", dataset_dir)]


def _expected_annotation_ext(dataset_name: str) -> str:
    return ".xml" if dataset_name == "heridal" else ".txt"


def inspect_dataset_directory(
    dataset_name: str,
    dataset_dir: Path,
    is_synthetic_fixture: bool = False,
) -> Dict[str, Any]:
    """Run non-destructive inspection on a local dataset directory and return manifest dict."""
    ds_name = dataset_name.lower().strip()
    if ds_name not in SUPPORTED_DATASETS:
        raise ValueError(f"Unsupported dataset '{dataset_name}'. Supported: {sorted(SUPPORTED_DATASETS)}")

    if not dataset_dir.exists() or not dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {dataset_dir}")

    all_files = [p for p in dataset_dir.rglob("*") if p.is_file() and p.name != "dataset_metadata.json"]
    if not all_files:
        raise ValueError(f"Dataset directory is empty: {dataset_dir}")

    metadata, meta_warning = load_dataset_metadata(dataset_dir, ds_name)
    warnings: List[str] = [meta_warning] if meta_warning else []

    images: List[ImageInfo] = []
    images_by_ref: Dict[str, ImageInfo] = {}
    all_annotations: List[ParsedAnnotation] = []
    all_issues: List[AnnotationIssue] = []
    missing_annotation_count = 0
    missing_image_count = 0

    ann_ext = _expected_annotation_ext(ds_name)
    splits = _discover_splits(dataset_dir)

    for split_name, split_root in splits:
        image_files = sorted(
            p for p in split_root.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
        )
        ann_files = sorted(
            p
            for p in split_root.rglob("*")
            if p.is_file() and p.suffix.lower() in {ann_ext, ".csv"} and p.name != "classes.txt"
        )

        # Map annotation files by stem for pairing
        ann_by_stem: Dict[str, Path] = {a.stem: a for a in ann_files}
        paired_ann_stems = set()

        for img_path in image_files:
            rel_img = img_path.relative_to(dataset_dir).as_posix()
            img_info, lib_warn = inspect_image(img_path, relative_path=rel_img, split=split_name)
            if lib_warn and lib_warn not in warnings:
                warnings.append(lib_warn)
            images.append(img_info)
            images_by_ref[rel_img] = img_info

            if not img_info.readable:
                all_issues.append(
                    AnnotationIssue(
                        filename=rel_img,
                        line_number=None,
                        issue_type="unreadable_image",
                        reason=img_info.error or "Image could not be decoded.",
                    )
                )

            ann_path = ann_by_stem.get(img_path.stem)
            if ann_path is None:
                missing_annotation_count += 1
                all_issues.append(
                    AnnotationIssue(
                        filename=rel_img,
                        line_number=None,
                        issue_type="missing_annotation",
                        reason=f"No matching annotation file ({ann_ext}) found for image.",
                    )
                )
                continue

            paired_ann_stems.add(img_path.stem)
            outcome = parse_annotation_file(
                dataset_name=ds_name,
                annotation_path=ann_path,
                image_ref=rel_img,
                split=split_name,
                image_width=img_info.width,
                image_height=img_info.height,
            )
            all_annotations.extend(outcome.annotations)
            all_issues.extend(outcome.issues)

        # Check orphan annotation files whose images are missing
        for stem, ann_path in ann_by_stem.items():
            if stem not in paired_ann_stems:
                missing_image_count += 1
                all_issues.append(
                    AnnotationIssue(
                        filename=ann_path.name,
                        line_number=None,
                        issue_type="missing_image",
                        reason=f"Annotation file '{ann_path.name}' has no matching image.",
                    )
                )

    all_issues = validate_annotations_against_images(all_annotations, images_by_ref, all_issues)
    all_issues.extend(detect_cross_split_overlap(images))

    stats = compute_dataset_statistics(
        images=images,
        annotations=all_annotations,
        issues=all_issues,
        missing_annotation_count=missing_annotation_count,
        missing_image_count=missing_image_count,
    )

    critical_issue_types = {
        "unreadable_image",
        "missing_image",
        "malformed_xml",
        "malformed_row",
        "negative_coordinates",
        "zero_or_invalid_box",
        "out_of_bounds_coordinates",
        "split_overlap_leakage",
    }
    has_critical_failures = (
        stats["total_image_count"] == 0
        or stats["readable_image_count"] == 0
        or any(iss.issue_type in critical_issue_types for iss in all_issues)
    )

    return {
        "dataset_name": ds_name,
        "is_synthetic_fixture": is_synthetic_fixture,
        "inspected_at_utc": datetime.now(timezone.utc).isoformat(),
        "metadata": metadata.to_dict(),
        "warnings": warnings,
        "statistics": stats,
        "issues": [asdict(iss) for iss in all_issues],
        "has_critical_failures": has_critical_failures,
    }
