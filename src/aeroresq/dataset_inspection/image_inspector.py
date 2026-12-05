"""Non-destructive image inspection with Pillow + stdlib fallback."""

from dataclasses import dataclass
import hashlib
import importlib
from pathlib import Path
import struct
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class ImageInfo:
    """Inspection result for a single image file."""

    relative_path: str
    split: str
    exists: bool
    readable: bool
    width: Optional[int]
    height: Optional[int]
    file_size_bytes: int
    sha256: Optional[str]
    error: Optional[str] = None


def _get_pil_image_module():
    try:
        return importlib.import_module("PIL.Image")
    except ImportError:
        return None


def _compute_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _stdlib_image_dimensions(path: Path) -> Tuple[Optional[int], Optional[int], Optional[str]]:
    """Minimal stdlib PNG/JPEG header parser used only when Pillow is unavailable."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        return None, None, f"Unreadable file: {exc}"

    if len(data) < 24:
        return None, None, "File too small to be a valid image."

    if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        return int(width), int(height), None

    if data.startswith(b"\xff\xd8"):
        idx = 2
        while idx + 9 < len(data):
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            if marker in {0xC0, 0xC1, 0xC2}:
                height, width = struct.unpack(">HH", data[idx + 5 : idx + 9])
                return int(width), int(height), None
            if marker in {0xD8, 0xD9} or (0xD0 <= marker <= 0xD7):
                idx += 2
            else:
                if idx + 4 > len(data):
                    break
                seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
                if seg_len < 2:
                    break
                idx += 2 + seg_len
        return None, None, "Could not parse JPEG SOF dimensions without Pillow."

    return None, None, "Unsupported image format without Pillow."


def inspect_image(
    image_path: Path,
    relative_path: str,
    split: str = "unspecified",
) -> Tuple[ImageInfo, Optional[str]]:
    """Inspect an image without modifying it; returns (ImageInfo, optional_library_warning)."""
    if not image_path.exists() or not image_path.is_file():
        return (
            ImageInfo(
                relative_path=relative_path,
                split=split,
                exists=False,
                readable=False,
                width=None,
                height=None,
                file_size_bytes=0,
                sha256=None,
                error="Image file does not exist.",
            ),
            None,
        )

    size_bytes = image_path.stat().st_size
    if size_bytes == 0:
        return (
            ImageInfo(
                relative_path=relative_path,
                split=split,
                exists=True,
                readable=False,
                width=None,
                height=None,
                file_size_bytes=0,
                sha256=None,
                error="Image file is empty (0 bytes).",
            ),
            None,
        )

    sha256 = _compute_sha256(image_path)
    pil_image = _get_pil_image_module()

    if pil_image is not None:
        try:
            with pil_image.open(image_path) as img:
                img.verify()
            with pil_image.open(image_path) as img:
                width, height = img.size
            return (
                ImageInfo(
                    relative_path=relative_path,
                    split=split,
                    exists=True,
                    readable=True,
                    width=int(width),
                    height=int(height),
                    file_size_bytes=size_bytes,
                    sha256=sha256,
                ),
                None,
            )
        except Exception as exc:
            return (
                ImageInfo(
                    relative_path=relative_path,
                    split=split,
                    exists=True,
                    readable=False,
                    width=None,
                    height=None,
                    file_size_bytes=size_bytes,
                    sha256=sha256,
                    error=f"Corrupted or unsupported image: {type(exc).__name__}",
                ),
                None,
            )

    # Fallback when Pillow is not installed
    width, height, err = _stdlib_image_dimensions(image_path)
    return (
        ImageInfo(
            relative_path=relative_path,
            split=split,
            exists=True,
            readable=err is None,
            width=width,
            height=height,
            file_size_bytes=size_bytes,
            sha256=sha256,
            error=err,
        ),
        "Pillow unavailable; used standard-library image header fallback.",
    )


def find_duplicate_hashes(images: List[ImageInfo]) -> Dict[str, List[str]]:
    """Group image relative paths by identical SHA-256 hashes (count > 1)."""
    by_hash: Dict[str, List[str]] = {}
    for img in images:
        if img.sha256:
            by_hash.setdefault(img.sha256, []).append(img.relative_path)
    return {h: paths for h, paths in by_hash.items() if len(paths) > 1}
