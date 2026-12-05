"""Upload validation for extensions, MIME types, magic signatures, and size limits."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile, status


@dataclass(frozen=True)
class ValidatedFileInfo:
    """Validated file classification metadata."""

    original_filename: str
    extension: str
    media_type: str  # "image" or "video"
    mime_type: str


_ALLOWED_EXTENSIONS: dict[str, tuple[str, set[str]]] = {
    ".jpg": ("image", {"image/jpeg", "image/jpg"}),
    ".jpeg": ("image", {"image/jpeg", "image/jpg"}),
    ".png": ("image", {"image/png"}),
    ".mp4": ("video", {"video/mp4", "application/mp4"}),
}


def sanitize_original_filename(raw_name: Optional[str]) -> str:
    """Strip directory components to prevent path traversal in stored metadata."""
    if not raw_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must include a filename.",
        )
    base_name = Path(raw_name).name.strip()
    if not base_name or base_name in {".", ".."}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid uploaded filename.",
        )
    return base_name


def validate_upload_metadata(upload: UploadFile) -> ValidatedFileInfo:
    """Validate file extension and declared MIME type before reading full stream."""
    safe_name = sanitize_original_filename(upload.filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file extension '{ext}'. Allowed: .jpg, .jpeg, .png, .mp4.",
        )

    media_type, allowed_mimes = _ALLOWED_EXTENSIONS[ext]
    declared_mime = (upload.content_type or "").lower().split(";")[0].strip()

    if declared_mime and declared_mime not in allowed_mimes and declared_mime != "application/octet-stream":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"MIME type '{declared_mime}' does not match extension '{ext}'.",
        )

    canonical_mime = declared_mime if declared_mime in allowed_mimes else sorted(allowed_mimes)[0]
    return ValidatedFileInfo(
        original_filename=safe_name,
        extension=ext,
        media_type=media_type,
        mime_type=canonical_mime,
    )


def verify_file_signature(file_path: Path, expected_extension: str) -> None:
    """Verify magic-byte signature of the saved file matches its extension."""
    with file_path.open("rb") as handle:
        header = handle.read(32)

    if len(header) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty or truncated.",
        )

    ext = expected_extension.lower()
    if ext in {".jpg", ".jpeg"}:
        if not header.startswith(b"\xff\xd8\xff"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match JPEG signature.",
            )
    elif ext == ".png":
        if not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match PNG signature.",
            )
    elif ext == ".mp4":
        # ISO Base Media File Format: 'ftyp' box typically at bytes 4..8
        if len(header) < 12 or header[4:8] != b"ftyp":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match MP4 container signature.",
            )
