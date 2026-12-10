"""Shared annotation parser models and registry."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ParsedAnnotation:
    """Normalized annotation record without mutating source files."""

    image_ref: str
    annotation_file: str
    line_number: int
    raw_class: str
    mapped_class: Optional[str]  # "potential_human" when valid human target, else None
    is_potential_human: bool
    x1: float
    y1: float
    x2: float
    y2: float
    frame_id: Optional[int] = None
    track_id: Optional[str] = None
    score: Optional[float] = None
    is_ignored: bool = False
    is_normalized: bool = False
    split: str = "unspecified"


@dataclass(frozen=True)
class AnnotationIssue:
    """Recorded annotation parsing or quality issue."""

    filename: str
    line_number: Optional[int]
    issue_type: str
    reason: str
    recommended_repair: Optional[str] = None


@dataclass
class FileParseOutcome:
    """Outcome of parsing a single annotation file."""

    annotations: List[ParsedAnnotation] = field(default_factory=list)
    issues: List[AnnotationIssue] = field(default_factory=list)
    is_empty: bool = False
    declared_width: Optional[int] = None
    declared_height: Optional[int] = None
    declared_image_filename: Optional[str] = None


def parse_annotation_file(
    dataset_name: str,
    annotation_path: Path,
    image_ref: str,
    split: str = "unspecified",
    image_width: Optional[int] = None,
    image_height: Optional[int] = None,
    class_names: Optional[Dict[int, str]] = None,
) -> FileParseOutcome:
    """Dispatch annotation parsing to the dataset-specific parser."""
    from ai_pipelines import exceptions as _  # noqa: F401 - ensure package importable if needed
    from aeroresq.dataset_inspection.annotation_parsers.heridal import parse_heridal_xml
    from aeroresq.dataset_inspection.annotation_parsers.okutama import parse_okutama_file
    from aeroresq.dataset_inspection.annotation_parsers.sard import parse_sard_yolo_txt
    from aeroresq.dataset_inspection.annotation_parsers.visdrone import parse_visdrone_txt

    name = dataset_name.lower().strip()
    if name == "visdrone":
        return parse_visdrone_txt(annotation_path, image_ref=image_ref, split=split)
    if name == "okutama":
        return parse_okutama_file(annotation_path, image_ref=image_ref, split=split)
    if name == "heridal":
        return parse_heridal_xml(annotation_path, image_ref=image_ref, split=split)
    if name == "sard":
        return parse_sard_yolo_txt(
            annotation_path,
            image_ref=image_ref,
            split=split,
            image_width=image_width,
            image_height=image_height,
            class_names=class_names,
        )
    raise ValueError(f"Unsupported dataset parser: {dataset_name}")
