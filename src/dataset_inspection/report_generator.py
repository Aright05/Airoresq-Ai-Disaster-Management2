"""JSON manifest and Markdown quality report writers."""

import json
from pathlib import Path
from typing import Any, Dict


def write_manifest_json(manifest: Dict[str, Any], output_path: Path) -> Path:
    """Write machine-readable inspection manifest JSON to designated directory."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return output_path


def write_quality_markdown(manifest: Dict[str, Any], output_path: Path) -> Path:
    """Render a concise human-readable Markdown quality summary from a manifest."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    stats = manifest["statistics"]
    meta = manifest["metadata"]
    issues = manifest["issues"]

    lines = [
        f"# Dataset Inspection Report: {manifest['dataset_name']}",
        "",
        f"- **Inspected At (UTC):** `{manifest['inspected_at_utc']}`",
        f"- **Synthetic Fixture:** `{manifest['is_synthetic_fixture']}`",
        f"- **License:** `{meta['license_name']}` (Permission Verified: `{meta['permission_verified']}`)",
        f"- **Critical Failures Detected:** `{manifest['has_critical_failures']}`",
        "",
        "## Statistics",
        f"- Total Images: {stats['total_image_count']} (Readable: {stats['readable_image_count']}, Unreadable: {stats['unreadable_image_count']})",
        f"- Total Annotations: {stats['total_annotation_count']} (Potential Human: {stats['potential_human_annotation_count']})",
        f"- Invalid Annotations: {stats['invalid_annotation_count']}",
        f"- Missing Annotations: {stats['missing_annotation_count']} | Missing Images: {stats['missing_image_count']}",
        f"- Duplicate Images (SHA-256): {stats['duplicate_image_count']}",
        f"- Small Objects (<1% area): {stats['relative_bbox_area']['small_object_count']}",
        "",
        f"## Recorded Issues ({len(issues)})",
    ]
    for iss in issues[:50]:
        lines.append(f"- `[{iss['issue_type']}]` `{iss['filename']}` (line {iss['line_number']}): {iss['reason']}")

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path
