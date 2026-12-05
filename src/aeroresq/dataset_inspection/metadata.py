"""Dataset provenance and licensing metadata schema and loader."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class DatasetMetadata:
    """Provenance and permission record for an inspected dataset."""

    dataset_name: str
    official_source: str = ""
    access_date: str = ""
    access_method: str = ""
    license_name: str = "UNVERIFIED"
    license_version: str = ""
    license_evidence_url: str = ""
    academic_non_commercial_status: str = "UNVERIFIED"
    commercial_use_status: str = "UNVERIFIED"
    modification_derivative_status: str = "UNVERIFIED"
    model_training_status: str = "UNVERIFIED"
    redistribution_status: str = "UNVERIFIED"
    weight_distribution_status: str = "UNVERIFIED"
    attribution_obligation: str = ""
    share_alike_obligation: str = "UNVERIFIED"
    permission_verified: bool = False
    dataset_version: str = ""
    source_archive_hash: str = ""
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize metadata to a JSON-compatible dictionary."""
        return asdict(self)


def load_dataset_metadata(dataset_dir: Path, dataset_name: str) -> tuple[DatasetMetadata, Optional[str]]:
    """Load dataset_metadata.json if present in dataset_dir, else return UNVERIFIED defaults."""
    meta_path = dataset_dir / "dataset_metadata.json"
    if not meta_path.exists():
        return (
            DatasetMetadata(
                dataset_name=dataset_name,
                notes="No dataset_metadata.json supplied; all permissions remain UNVERIFIED.",
            ),
            "dataset_metadata.json not found; permissions defaulted to UNVERIFIED.",
        )

    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return (
            DatasetMetadata(
                dataset_name=dataset_name,
                notes=f"Failed to parse dataset_metadata.json ({type(exc).__name__}); permissions UNVERIFIED.",
            ),
            f"Malformed dataset_metadata.json: {type(exc).__name__}",
        )

    return (
        DatasetMetadata(
            dataset_name=str(raw.get("dataset_name") or dataset_name),
            official_source=str(raw.get("official_source", "")),
            access_date=str(raw.get("access_date", "")),
            access_method=str(raw.get("access_method", "")),
            license_name=str(raw.get("license_name") or "UNVERIFIED"),
            license_version=str(raw.get("license_version", "")),
            license_evidence_url=str(raw.get("license_evidence_url", "")),
            academic_non_commercial_status=str(raw.get("academic_non_commercial_status") or "UNVERIFIED"),
            commercial_use_status=str(raw.get("commercial_use_status") or "UNVERIFIED"),
            modification_derivative_status=str(raw.get("modification_derivative_status") or "UNVERIFIED"),
            model_training_status=str(raw.get("model_training_status") or "UNVERIFIED"),
            redistribution_status=str(raw.get("redistribution_status") or "UNVERIFIED"),
            weight_distribution_status=str(raw.get("weight_distribution_status") or "UNVERIFIED"),
            attribution_obligation=str(raw.get("attribution_obligation", "")),
            share_alike_obligation=str(raw.get("share_alike_obligation") or "UNVERIFIED"),
            permission_verified=bool(raw.get("permission_verified", False)),
            dataset_version=str(raw.get("dataset_version", "")),
            source_archive_hash=str(raw.get("source_archive_hash", "")),
            notes=str(raw.get("notes", "")),
        ),
        None,
    )
