"""Synthetic tests for image inspection, stdlib fallback, SHA-256 duplicates, and bbox validators."""

from pathlib import Path

from PIL import Image

from aeroresq.dataset_inspection import image_inspector
from aeroresq.dataset_inspection.annotation_parsers import ParsedAnnotation
from aeroresq.dataset_inspection.validators import (
    detect_cross_split_overlap,
    validate_annotations_against_images,
)


def _save_png(path: Path, size: tuple[int, int] = (100, 80), color: tuple[int, int, int] = (10, 20, 30)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color=color).save(path, format="PNG")


def test_image_inspector_valid_corrupt_and_stdlib_fallback(tmp_path: Path, monkeypatch) -> None:
    """Verify readable image, unreadable corrupt image, and stdlib fallback when Pillow absent."""
    good = tmp_path / "good.png"
    _save_png(good, (120, 90))
    info_ok, warn_ok = image_inspector.inspect_image(good, "good.png", split="train")
    assert info_ok.readable is True
    assert info_ok.width == 120 and info_ok.height == 90
    assert info_ok.sha256 is not None
    assert warn_ok is None

    corrupt = tmp_path / "corrupt.png"
    corrupt.write_bytes(b"not_an_image_at_all_123456")
    info_bad, _ = image_inspector.inspect_image(corrupt, "corrupt.png", split="train")
    assert info_bad.readable is False
    assert info_bad.error is not None

    # Mock missing Pillow -> stdlib PNG header fallback must still read 120x90
    monkeypatch.setattr(image_inspector, "_get_pil_image_module", lambda: None)
    info_fb, warn_fb = image_inspector.inspect_image(good, "good.png", split="train")
    assert info_fb.readable is True
    assert info_fb.width == 120 and info_fb.height == 90
    assert warn_fb is not None and "fallback" in warn_fb.lower()


def test_duplicate_hashes_and_cross_split_overlap(tmp_path: Path) -> None:
    """Verify identical SHA-256 images are detected within and across splits."""
    p_train = tmp_path / "train" / "a.png"
    p_val = tmp_path / "val" / "a_copy.png"
    _save_png(p_train, (64, 64), (5, 5, 5))
    _save_png(p_val, (64, 64), (5, 5, 5))

    i1, _ = image_inspector.inspect_image(p_train, "train/a.png", split="train")
    i2, _ = image_inspector.inspect_image(p_val, "val/a_copy.png", split="val")

    dups = image_inspector.find_duplicate_hashes([i1, i2])
    assert len(dups) == 1
    overlap = detect_cross_split_overlap([i1, i2])
    assert len(overlap) == 1
    assert overlap[0].issue_type == "split_overlap_leakage"


def test_annotation_validators_catch_geometry_and_duplicates(tmp_path: Path) -> None:
    """Verify negative, zero-width, out-of-bounds, and duplicate annotations are flagged."""
    p = tmp_path / "img.png"
    _save_png(p, (100, 100))
    img_info, _ = image_inspector.inspect_image(p, "img.png")
    images_by_ref = {"img.png": img_info}

    anns = [
        ParsedAnnotation("img.png", "img.txt", 1, "pedestrian", "potential_human", True, -5, 10, 20, 30),
        ParsedAnnotation("img.png", "img.txt", 2, "pedestrian", "potential_human", True, 10, 10, 10, 30),
        ParsedAnnotation("img.png", "img.txt", 3, "pedestrian", "potential_human", True, 10, 10, 150, 30),
        ParsedAnnotation("img.png", "img.txt", 4, "pedestrian", "potential_human", True, 10, 10, 20, 30),
        ParsedAnnotation("img.png", "img.txt", 5, "pedestrian", "potential_human", True, 10, 10, 20, 30),
    ]
    issues = validate_annotations_against_images(anns, images_by_ref, [])
    types = {i.issue_type for i in issues}
    assert {
        "negative_coordinates",
        "zero_or_invalid_box",
        "out_of_bounds_coordinates",
        "duplicate_annotation",
    }.issubset(types)
