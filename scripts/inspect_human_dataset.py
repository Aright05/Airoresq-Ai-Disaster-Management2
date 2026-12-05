"""CLI entry point for inspecting a local human-detection dataset directory."""

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aeroresq.dataset_inspection.config import InspectionConfig, SUPPORTED_DATASETS
from aeroresq.dataset_inspection.manifest import inspect_dataset_directory
from aeroresq.dataset_inspection.report_generator import write_manifest_json, write_quality_markdown


def build_parser() -> argparse.ArgumentParser:
    """Construct CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Inspect and validate a local aerial human-detection dataset without modifying source files."
    )
    parser.add_argument(
        "--dataset",
        required=True,
        choices=sorted(SUPPORTED_DATASETS),
        help="Target dataset format (visdrone, okutama, heridal, sard).",
    )
    parser.add_argument(
        "--path",
        required=True,
        help="Local path to the dataset directory.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON manifest to stdout.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Optional override for manifest/report output directory (defaults to data/manifests & data/dataset_reports).",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Mark inspection as a synthetic test fixture.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run dataset inspection CLI and return non-zero on missing/empty/critical failures."""
    parser = build_parser()
    args = parser.parse_args(argv)
    dataset_path = Path(args.path).resolve()

    try:
        manifest = inspect_dataset_directory(
            dataset_name=args.dataset,
            dataset_dir=dataset_path,
            is_synthetic_fixture=args.synthetic,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    cfg = InspectionConfig()
    if args.output_dir:
        out_base = Path(args.output_dir).resolve()
        manifest_path = out_base / f"{args.dataset}_manifest.json"
        report_path = out_base / f"{args.dataset}_quality_report.md"
    else:
        manifest_path = cfg.manifests_dir / f"{args.dataset}_manifest.json"
        report_path = cfg.reports_dir / f"{args.dataset}_quality_report.md"

    write_manifest_json(manifest, manifest_path)
    write_quality_markdown(manifest, report_path)

    if args.json:
        print(json.dumps(manifest, indent=2))
    else:
        stats = manifest["statistics"]
        print(f"Dataset: {manifest['dataset_name']} (synthetic={manifest['is_synthetic_fixture']})")
        print(f"Images: {stats['readable_image_count']}/{stats['total_image_count']} readable")
        print(
            f"Annotations: {stats['total_annotation_count']} total, "
            f"{stats['potential_human_annotation_count']} potential_human"
        )
        print(f"Issues: {len(manifest['issues'])} (critical={manifest['has_critical_failures']})")
        print(f"Manifest written to: {manifest_path}")
        print(f"Report written to: {report_path}")

    return 1 if manifest["has_critical_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
