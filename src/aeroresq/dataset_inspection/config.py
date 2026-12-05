"""Configuration constants and paths for human-detection dataset inspection."""

from dataclasses import dataclass
from pathlib import Path
from typing import FrozenSet

SUPPORTED_DATASETS: FrozenSet[str] = frozenset({"visdrone", "okutama", "heridal", "sard"})
SUPPORTED_IMAGE_EXTENSIONS: FrozenSet[str] = frozenset({".jpg", ".jpeg", ".png", ".bmp"})
SMALL_OBJECT_AREA_RATIO_THRESHOLD: float = 0.01  # < 1% of image area


@dataclass(frozen=True)
class InspectionConfig:
    """Paths and thresholds for dataset inspection."""

    project_root: Path = Path(__file__).resolve().parents[3]
    manifests_dir: Path = project_root / "data" / "manifests" / "human_detection"
    reports_dir: Path = project_root / "data" / "dataset_reports"
    small_object_area_ratio: float = SMALL_OBJECT_AREA_RATIO_THRESHOLD
