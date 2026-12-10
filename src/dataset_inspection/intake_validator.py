"""Non-destructive dataset intake, licensing, and archive SHA-256 validation."""

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import List, Literal, Optional

from aeroresq.dataset_inspection.metadata import DatasetMetadata

IntendedUse = Literal["academic_research", "commercial"]
_VALID_PERMISSION_STATES = {"PERMITTED", "NOT_PERMITTED", "CONDITIONAL", "UNVERIFIED"}


@dataclass(frozen=True)
class IntakeValidationResult:
    """Result of validating dataset intake metadata and optional archive checksum."""

    valid_metadata: bool
    approved_for_training: bool
    intended_use: str
    computed_archive_sha256: Optional[str]
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def compute_archive_sha256(archive_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a dataset archive without modifying it."""
    if not archive_path.exists() or not archive_path.is_file():
        raise FileNotFoundError(f"Archive file does not exist: {archive_path}")
    digest = hashlib.sha256()
    with archive_path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def validate_dataset_intake(
    metadata: DatasetMetadata,
    archive_path: Optional[Path] = None,
    intended_use: IntendedUse = "academic_research",
) -> IntakeValidationResult:
    """Validate intake metadata completeness, contradictions, and archive SHA-256.

    UNVERIFIED permissions are never treated as approval for training.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not metadata.dataset_name.strip():
        errors.append("dataset_name is required.")
    if not metadata.official_source.strip():
        errors.append("official_source URL is required.")
    if not metadata.access_date.strip():
        errors.append("access_date is required.")

    perm_fields = {
        "academic_non_commercial_status": metadata.academic_non_commercial_status,
        "commercial_use_status": metadata.commercial_use_status,
        "modification_derivative_status": metadata.modification_derivative_status,
        "model_training_status": metadata.model_training_status,
        "redistribution_status": metadata.redistribution_status,
        "weight_distribution_status": metadata.weight_distribution_status,
    }
    for field_name, val in perm_fields.items():
        if val not in _VALID_PERMISSION_STATES:
            errors.append(
                f"Invalid permission state '{val}' for {field_name}. "
                f"Allowed: {sorted(_VALID_PERMISSION_STATES)}"
            )

    # Contradiction checks
    if metadata.permission_verified:
        if metadata.license_name.strip().upper() == "UNVERIFIED" or not metadata.license_name.strip():
            errors.append("Contradiction: permission_verified=True cannot have license_name='UNVERIFIED'.")
        if not metadata.license_evidence_url.strip():
            errors.append("Contradiction: permission_verified=True requires a non-empty license_evidence_url.")

    if metadata.commercial_use_status == "PERMITTED":
        if not metadata.license_evidence_url.strip() or metadata.license_name.strip().upper() == "UNVERIFIED":
            errors.append("Contradiction: commercial_use_status='PERMITTED' requires verified license_evidence_url.")
        if "NC" in metadata.license_name.upper() or "NONCOMMERCIAL" in metadata.license_name.upper():
            errors.append(
                f"Contradiction: commercial_use_status='PERMITTED' conflicts with NonCommercial license '{metadata.license_name}'."
            )

    if (
        metadata.model_training_status == "PERMITTED"
        and metadata.academic_non_commercial_status == "NOT_PERMITTED"
        and metadata.commercial_use_status == "NOT_PERMITTED"
    ):
        errors.append(
            "Contradiction: model_training_status='PERMITTED' when both academic and commercial use are NOT_PERMITTED."
        )

    # Archive SHA-256 verification
    computed_sha: Optional[str] = None
    if archive_path is not None:
        try:
            computed_sha = compute_archive_sha256(archive_path)
            if metadata.source_archive_hash.strip():
                expected = metadata.source_archive_hash.strip().lower()
                if computed_sha.lower() != expected:
                    errors.append(
                        f"Archive SHA-256 mismatch: expected {expected}, computed {computed_sha}."
                    )
            else:
                warnings.append("Archive SHA-256 computed, but metadata.source_archive_hash was blank.")
        except FileNotFoundError as exc:
            errors.append(str(exc))

    # UNVERIFIED permissions never grant training approval
    if metadata.academic_non_commercial_status == "UNVERIFIED":
        warnings.append("academic_non_commercial_status is UNVERIFIED.")
    if metadata.commercial_use_status == "UNVERIFIED":
        warnings.append("commercial_use_status is UNVERIFIED.")
    if metadata.model_training_status == "UNVERIFIED":
        warnings.append("model_training_status is UNVERIFIED.")

    intended_ok = (
        metadata.academic_non_commercial_status == "PERMITTED"
        if intended_use == "academic_research"
        else metadata.commercial_use_status == "PERMITTED"
    )
    approved_for_training = (
        len(errors) == 0
        and metadata.permission_verified is True
        and bool(metadata.license_evidence_url.strip())
        and metadata.model_training_status == "PERMITTED"
        and intended_ok
    )

    return IntakeValidationResult(
        valid_metadata=(len(errors) == 0),
        approved_for_training=approved_for_training,
        intended_use=intended_use,
        computed_archive_sha256=computed_sha,
        errors=errors,
        warnings=warnings,
    )
