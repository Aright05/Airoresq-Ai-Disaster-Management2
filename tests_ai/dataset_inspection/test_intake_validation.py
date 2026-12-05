"""Synthetic tests for dataset intake licensing validation and archive SHA-256 verification."""

import hashlib
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_dataset_intake as intake_cli
from aeroresq.dataset_inspection.intake_validator import (
    compute_archive_sha256,
    validate_dataset_intake,
)
from aeroresq.dataset_inspection.metadata import DatasetMetadata, load_dataset_metadata


def test_missing_license_evidence_rejected() -> None:
    """Verify permission_verified=True without license_evidence_url is rejected."""
    meta = DatasetMetadata(
        dataset_name="visdrone",
        official_source="https://github.com/VisDrone/VisDrone-Dataset",
        access_date="2026-12-04",
        license_name="CC BY-NC-SA 3.0",
        license_evidence_url="",
        academic_non_commercial_status="PERMITTED",
        model_training_status="PERMITTED",
        permission_verified=True,
    )
    res = validate_dataset_intake(meta, intended_use="academic_research")
    assert res.valid_metadata is False
    assert res.approved_for_training is False
    assert any("license_evidence_url" in err for err in res.errors)


def test_unverified_permissions_never_approve_training() -> None:
    """Verify UNVERIFIED permissions cannot be interpreted as approval."""
    meta = DatasetMetadata(
        dataset_name="heridal",
        official_source="https://www.mdpi.com/",
        access_date="2026-12-04",
        license_name="UNVERIFIED",
        academic_non_commercial_status="UNVERIFIED",
        commercial_use_status="UNVERIFIED",
        model_training_status="UNVERIFIED",
        permission_verified=False,
    )
    res = validate_dataset_intake(meta, intended_use="academic_research")
    assert res.valid_metadata is True
    assert res.approved_for_training is False
    assert any("UNVERIFIED" in w for w in res.warnings)


def test_verified_academic_vs_commercial_separation() -> None:
    """Verify Okutama-Action CC BY-NC-SA 3.0 is approved for academic use only, not commercial."""
    meta = DatasetMetadata(
        dataset_name="okutama",
        dataset_version="1.0",
        official_source="http://okutama-action.org/",
        access_date="2026-12-04",
        license_name="CC BY-NC-SA 3.0",
        license_version="3.0",
        license_evidence_url="https://github.com/miquelmarti/Okutama-Action",
        academic_non_commercial_status="PERMITTED",
        commercial_use_status="NOT_PERMITTED",
        modification_derivative_status="CONDITIONAL",
        model_training_status="PERMITTED",
        redistribution_status="CONDITIONAL",
        weight_distribution_status="UNVERIFIED",
        permission_verified=True,
    )
    acad = validate_dataset_intake(meta, intended_use="academic_research")
    assert acad.valid_metadata is True
    assert acad.approved_for_training is True

    comm = validate_dataset_intake(meta, intended_use="commercial")
    assert comm.valid_metadata is True
    assert comm.approved_for_training is False


def test_invalid_and_contradictory_metadata_rejected() -> None:
    """Verify contradictory NC + commercial=PERMITTED and invalid states are rejected."""
    bad = DatasetMetadata(
        dataset_name="",
        official_source="",
        access_date="",
        license_name="CC BY-NC-SA 3.0",
        license_evidence_url="http://okutama-action.org/",
        commercial_use_status="PERMITTED",
        model_training_status="MAYBE",
    )
    res = validate_dataset_intake(bad)
    assert res.valid_metadata is False
    assert res.approved_for_training is False
    assert len(res.errors) >= 4


def test_archive_sha256_verification_and_immutability(tmp_path: Path) -> None:
    """Verify SHA-256 calculation, mismatch detection, and zero source mutation."""
    archive = tmp_path / "sample_dataset.zip"
    original_bytes = b"synthetic-archive-payload-for-sha256-check"
    archive.write_bytes(original_bytes)
    expected_sha = hashlib.sha256(original_bytes).hexdigest()

    assert compute_archive_sha256(archive) == expected_sha

    meta_ok = DatasetMetadata(
        dataset_name="okutama",
        official_source="http://okutama-action.org/",
        access_date="2026-12-04",
        license_name="CC BY-NC-SA 3.0",
        license_evidence_url="http://okutama-action.org/",
        academic_non_commercial_status="PERMITTED",
        commercial_use_status="NOT_PERMITTED",
        model_training_status="PERMITTED",
        permission_verified=True,
        source_archive_hash=expected_sha,
    )
    res_ok = validate_dataset_intake(meta_ok, archive_path=archive, intended_use="academic_research")
    assert res_ok.valid_metadata is True
    assert res_ok.computed_archive_sha256 == expected_sha

    meta_bad = DatasetMetadata(
        dataset_name="okutama",
        official_source="http://okutama-action.org/",
        access_date="2026-12-04",
        source_archive_hash="0" * 64,
    )
    res_bad = validate_dataset_intake(meta_bad, archive_path=archive)
    assert res_bad.valid_metadata is False
    assert any("SHA-256 mismatch" in err for err in res_bad.errors)

    # Confirm archive bytes remain completely unmodified
    assert archive.read_bytes() == original_bytes

    # CLI returns non-zero when metadata is missing/unverified
    ds_dir = tmp_path / "unverified_ds"
    ds_dir.mkdir()
    (ds_dir / "dataset_metadata.json").write_text(json.dumps({"dataset_name": "visdrone"}), encoding="utf-8")
    loaded, _ = load_dataset_metadata(ds_dir, "visdrone")
    assert loaded.license_name == "UNVERIFIED"
    assert intake_cli.main(["--dataset", "visdrone", "--path", str(ds_dir)]) == 1
