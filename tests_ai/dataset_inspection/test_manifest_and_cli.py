"""Synthetic tests for manifest generation, report generation, and CLI exit codes."""

import json
from pathlib import Path
import sys

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import inspect_human_dataset as cli
from aeroresq.dataset_inspection.manifest import inspect_dataset_directory


def _build_clean_synthetic_visdrone(root: Path) -> None:
    (root / "train" / "images").mkdir(parents=True, exist_ok=True)
    (root / "train" / "annotations").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (200, 200), color=(40, 80, 120)).save(root / "train" / "images" / "s1.png")
    (root / "train" / "annotations" / "s1.txt").write_text("10,10,10,10,1,1,0,0\n", encoding="utf-8")


def test_cli_clean_synthetic_dataset_returns_zero_and_writes_outputs(tmp_path: Path) -> None:
    """Verify CLI returns 0 and writes JSON manifest and Markdown report for clean synthetic data."""
    ds_dir = tmp_path / "visdrone_syn"
    out_dir = tmp_path / "out"
    _build_clean_synthetic_visdrone(ds_dir)

    rc = cli.main(["--dataset", "visdrone", "--path", str(ds_dir), "--output-dir", str(out_dir), "--synthetic"])
    assert rc == 0
    manifest_file = out_dir / "visdrone_manifest.json"
    report_file = out_dir / "visdrone_quality_report.md"
    assert manifest_file.exists()
    assert report_file.exists()

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert manifest["is_synthetic_fixture"] is True
    assert manifest["metadata"]["license_name"] == "UNVERIFIED"
    assert manifest["statistics"]["potential_human_annotation_count"] == 1
    assert manifest["statistics"]["relative_bbox_area"]["small_object_count"] == 1


def test_cli_empty_and_missing_directories_return_nonzero(tmp_path: Path) -> None:
    """Verify empty and non-existent directories return exit code 2."""
    empty_dir = tmp_path / "empty_ds"
    empty_dir.mkdir()
    assert cli.main(["--dataset", "visdrone", "--path", str(empty_dir)]) == 2
    assert cli.main(["--dataset", "visdrone", "--path", str(tmp_path / "does_not_exist")]) == 2


def test_missing_image_causes_critical_failure_exit_code_1(tmp_path: Path) -> None:
    """Verify orphan annotation (missing image) triggers has_critical_failures=True and exit code 1."""
    ds_dir = tmp_path / "broken_sard"
    out_dir = tmp_path / "out_sard"
    (ds_dir / "labels").mkdir(parents=True)
    (ds_dir / "images").mkdir(parents=True)
    # Create one valid pair + one orphan annotation
    Image.new("RGB", (100, 100), color=(0, 0, 0)).save(ds_dir / "images" / "ok.png")
    (ds_dir / "labels" / "ok.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")
    (ds_dir / "labels" / "orphan.txt").write_text("0 0.5 0.5 0.1 0.1\n", encoding="utf-8")

    manifest = inspect_dataset_directory("sard", ds_dir, is_synthetic_fixture=True)
    assert manifest["statistics"]["missing_image_count"] == 1
    assert manifest["has_critical_failures"] is True

    rc = cli.main(["--dataset", "sard", "--path", str(ds_dir), "--output-dir", str(out_dir), "--synthetic"])
    assert rc == 1
