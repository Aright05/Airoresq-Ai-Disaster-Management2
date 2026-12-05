"""Secure local file storage utilities for mission media and extracted frames."""

import hashlib
from pathlib import Path
import shutil
import uuid

from app.core.config import get_settings


def get_storage_root() -> Path:
    """Return the resolved root directory for local media storage."""
    root = Path(get_settings().storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def resolve_storage_path(relative_path: str) -> Path:
    """Resolve a relative storage path and block path traversal outside storage_dir."""
    root = get_storage_root()
    candidate = (root / relative_path).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("Invalid storage path: traversal outside storage directory is forbidden.")
    return candidate


def generate_media_storage_relative_path(mission_id: str, extension: str) -> tuple[str, str]:
    """Generate a UUID-based media ID and safe relative storage path."""
    media_id = str(uuid.uuid4())
    safe_ext = extension.lower().lstrip(".")
    rel_path = f"missions/{mission_id}/{media_id}/source.{safe_ext}"
    return media_id, rel_path


def get_frames_dir(mission_id: str, media_id: str) -> Path:
    """Return the dedicated directory for extracted frames of a media item."""
    rel_dir = f"missions/{mission_id}/{media_id}/frames"
    return resolve_storage_path(rel_dir)


def compute_sha256_file(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file using bounded memory chunks."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def safe_remove_path(path: Path) -> None:
    """Best-effort removal of a file or directory tree without raising."""
    try:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        elif path.exists():
            path.unlink(missing_ok=True)
    except OSError:
        pass
