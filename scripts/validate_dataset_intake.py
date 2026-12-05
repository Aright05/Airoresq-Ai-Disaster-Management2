"""CLI utility for validating dataset intake metadata and optional archive SHA-256."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aeroresq.dataset_inspection.intake_validator import validate_dataset_intake
from aeroresq.dataset_inspection.metadata import load_dataset_metadata


def main(argv: list[str] | None = None) -> int:
    """Validate dataset_metadata.json and optional archive checksum."""
    parser = argparse.ArgumentParser(
        description="Validate dataset intake licensing metadata and optional archive SHA-256."
    )
    parser.add_argument("--dataset", required=True, help="Dataset name (visdrone, okutama, heridal, sard).")
    parser.add_argument("--path", required=True, help="Directory containing dataset_metadata.json.")
    parser.add_argument("--archive", default=None, help="Optional path to original archive file for SHA-256 check.")
    parser.add_argument(
        "--intended-use",
        default="academic_research",
        choices=["academic_research", "commercial"],
        help="Intended usage context.",
    )
    args = parser.parse_args(argv)

    dataset_dir = Path(args.path).resolve()
    metadata, load_warn = load_dataset_metadata(dataset_dir, args.dataset)
    archive_path = Path(args.archive).resolve() if args.archive else None

    result = validate_dataset_intake(
        metadata=metadata,
        archive_path=archive_path,
        intended_use=args.intended_use,
    )
    payload = asdict(result)
    if load_warn:
        payload["warnings"].insert(0, load_warn)

    print(json.dumps(payload, indent=2))
    return 0 if result.valid_metadata and result.approved_for_training else 1


if __name__ == "__main__":
    raise SystemExit(main())
