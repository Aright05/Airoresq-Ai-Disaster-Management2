"""EXIF GPS and timestamp extraction for drone images."""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import exifread


@dataclass(frozen=True)
class ExifExtractionResult:
    """Normalized EXIF GPS and camera metadata."""

    latitude: Optional[float]
    longitude: Optional[float]
    altitude_meters: Optional[float]
    gps_timestamp: Optional[datetime]
    exif_timestamp: Optional[datetime]
    camera_info: Optional[str]
    precision_level: str  # "EXACT_FRAME_GPS" or "UNAVAILABLE"
    has_valid_gps: bool


def _ratio_to_float(ratio: Any) -> Optional[float]:
    """Convert an exifread Ratio or numeric value to float safely."""
    try:
        if hasattr(ratio, "num") and hasattr(ratio, "den"):
            if ratio.den == 0:
                return None
            return float(ratio.num) / float(ratio.den)
        return float(ratio)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _dms_to_decimal(dms_tag: Any, ref_tag: Any, positive_refs: set[str], negative_refs: set[str]) -> Optional[float]:
    """Convert DMS (degrees, minutes, seconds) EXIF tag + hemisphere ref to decimal degrees."""
    if dms_tag is None or ref_tag is None:
        return None

    values = getattr(dms_tag, "values", None)
    if not values or len(values) != 3:
        return None

    deg = _ratio_to_float(values[0])
    minutes = _ratio_to_float(values[1])
    seconds = _ratio_to_float(values[2])
    if deg is None or minutes is None or seconds is None:
        return None
    if deg < 0 or minutes < 0 or seconds < 0 or minutes >= 60 or seconds >= 60:
        return None

    decimal = deg + (minutes / 60.0) + (seconds / 3600.0)
    ref = str(getattr(ref_tag, "values", ref_tag)).strip().upper()
    if ref in negative_refs:
        decimal = -decimal
    elif ref not in positive_refs:
        return None

    return round(decimal, 7)


def _parse_exif_datetime(raw_value: Any) -> Optional[datetime]:
    """Parse EXIF 'YYYY:MM:DD HH:MM:SS' string into UTC datetime."""
    if raw_value is None:
        return None
    text_val = str(raw_value).strip()
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text_val, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _parse_gps_timestamp(tags: dict[str, Any]) -> Optional[datetime]:
    """Combine GPSDateStamp and GPSTimeStamp into a UTC datetime when present."""
    date_tag = tags.get("GPS GPSDate") or tags.get("GPS GPSDateStamp")
    time_tag = tags.get("GPS GPSTimeStamp")
    if not date_tag or not time_tag:
        return None

    date_str = str(date_tag).strip()
    time_vals = getattr(time_tag, "values", None)
    if not time_vals or len(time_vals) != 3:
        return None

    hour = _ratio_to_float(time_vals[0])
    minute = _ratio_to_float(time_vals[1])
    second = _ratio_to_float(time_vals[2])
    if hour is None or minute is None or second is None:
        return None

    try:
        base_date = datetime.strptime(date_str, "%Y:%m:%d")
        return base_date.replace(
            hour=int(hour),
            minute=int(minute),
            second=int(second),
            tzinfo=timezone.utc,
        )
    except ValueError:
        return None


def extract_exif_metadata(image_path: Path) -> ExifExtractionResult:
    """Extract GPS coordinates, altitude, timestamps, and camera info from an image."""
    try:
        with image_path.open("rb") as handle:
            tags = exifread.process_file(handle, details=False)
    except OSError:
        return ExifExtractionResult(
            latitude=None,
            longitude=None,
            altitude_meters=None,
            gps_timestamp=None,
            exif_timestamp=None,
            camera_info=None,
            precision_level="UNAVAILABLE",
            has_valid_gps=False,
        )

    make = str(tags.get("Image Make", "")).strip()
    model = str(tags.get("Image Model", "")).strip()
    camera_info = " ".join(part for part in (make, model) if part) or None

    exif_timestamp = _parse_exif_datetime(
        tags.get("EXIF DateTimeOriginal") or tags.get("Image DateTime")
    )

    lat = _dms_to_decimal(
        tags.get("GPS GPSLatitude"),
        tags.get("GPS GPSLatitudeRef"),
        positive_refs={"N"},
        negative_refs={"S"},
    )
    lon = _dms_to_decimal(
        tags.get("GPS GPSLongitude"),
        tags.get("GPS GPSLongitudeRef"),
        positive_refs={"E"},
        negative_refs={"W"},
    )

    # Validate coordinate ranges strictly
    valid_coords = (
        lat is not None
        and lon is not None
        and -90.0 <= lat <= 90.0
        and -180.0 <= lon <= 180.0
    )
    if not valid_coords:
        return ExifExtractionResult(
            latitude=None,
            longitude=None,
            altitude_meters=None,
            gps_timestamp=None,
            exif_timestamp=exif_timestamp,
            camera_info=camera_info,
            precision_level="UNAVAILABLE",
            has_valid_gps=False,
        )

    altitude_meters: Optional[float] = None
    alt_tag = tags.get("GPS GPSAltitude")
    if alt_tag and getattr(alt_tag, "values", None):
        alt_val = _ratio_to_float(alt_tag.values[0])
        if alt_val is not None:
            alt_ref = tags.get("GPS GPSAltitudeRef")
            if alt_ref and getattr(alt_ref, "values", None) and alt_ref.values[0] == 1:
                alt_val = -alt_val
            altitude_meters = round(alt_val, 3)

    gps_timestamp = _parse_gps_timestamp(tags) or exif_timestamp

    return ExifExtractionResult(
        latitude=lat,
        longitude=lon,
        altitude_meters=altitude_meters,
        gps_timestamp=gps_timestamp,
        exif_timestamp=exif_timestamp,
        camera_info=camera_info,
        precision_level="EXACT_FRAME_GPS",
        has_valid_gps=True,
    )
