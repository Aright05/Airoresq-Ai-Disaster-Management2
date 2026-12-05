"""Timestamp-based GPS association and linear interpolation service."""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.detection_location import DetectionLocation
from app.models.media import UploadedMedia
from app.models.mission import Mission
from app.schemas.frame import ExtractedFrameInfo
from app.schemas.telemetry import PrecisionLevel, TelemetryRecordSchema


@dataclass(frozen=True)
class AssociatedLocation:
    """Resolved geolocation for a single frame timestamp."""

    frame_index: int
    latitude: Optional[float]
    longitude: Optional[float]
    altitude_meters: Optional[float]
    heading_degrees: Optional[float]
    precision_level: PrecisionLevel
    source_type: str
    recorded_at: Optional[datetime]


def associate_timestamp_with_telemetry(
    frame_index: int,
    target_timestamp_seconds: float,
    telemetry_records: List[TelemetryRecordSchema],
    source_type: str,
    max_gap_seconds: Optional[float] = None,
    exact_tolerance_seconds: float = 0.25,
    mission_base_lat: Optional[float] = None,
    mission_base_lon: Optional[float] = None,
) -> AssociatedLocation:
    """
    Associate a frame timestamp with sorted telemetry using exact match or linear interpolation.

    Limitations:
    - Linear interpolation assumes constant drone velocity between surrounding samples.
    - No extrapolation is performed outside the first and last telemetry timestamps.
    - Gaps larger than max_gap_seconds (default 10.0s) are never interpolated.
    """
    gap_limit = (
        max_gap_seconds
        if max_gap_seconds is not None
        else get_settings().max_interpolation_gap_seconds
    )

    sorted_records = sorted(telemetry_records, key=lambda r: r.timestamp_seconds)

    if sorted_records:
        # 1. Exact / near-exact match
        nearest = min(sorted_records, key=lambda r: abs(r.timestamp_seconds - target_timestamp_seconds))
        if abs(nearest.timestamp_seconds - target_timestamp_seconds) <= exact_tolerance_seconds:
            return AssociatedLocation(
                frame_index=frame_index,
                latitude=nearest.latitude,
                longitude=nearest.longitude,
                altitude_meters=nearest.altitude_meters,
                heading_degrees=nearest.heading_degrees,
                precision_level="EXACT_FRAME_GPS",
                source_type=source_type,
                recorded_at=nearest.recorded_at,
            )

        # 2. Linear interpolation strictly within [first_ts, last_ts]
        first_ts = sorted_records[0].timestamp_seconds
        last_ts = sorted_records[-1].timestamp_seconds
        if first_ts < target_timestamp_seconds < last_ts:
            before = None
            after = None
            for idx in range(len(sorted_records) - 1):
                left = sorted_records[idx]
                right = sorted_records[idx + 1]
                if left.timestamp_seconds <= target_timestamp_seconds <= right.timestamp_seconds:
                    before, after = left, right
                    break

            if before is not None and after is not None:
                gap = after.timestamp_seconds - before.timestamp_seconds
                if 0 < gap <= gap_limit:
                    alpha = (target_timestamp_seconds - before.timestamp_seconds) / gap
                    interp_lat = round(before.latitude + alpha * (after.latitude - before.latitude), 7)
                    interp_lon = round(before.longitude + alpha * (after.longitude - before.longitude), 7)

                    if -90.0 <= interp_lat <= 90.0 and -180.0 <= interp_lon <= 180.0:
                        interp_alt = None
                        if before.altitude_meters is not None and after.altitude_meters is not None:
                            interp_alt = round(
                                before.altitude_meters + alpha * (after.altitude_meters - before.altitude_meters),
                                3,
                            )
                        return AssociatedLocation(
                            frame_index=frame_index,
                            latitude=interp_lat,
                            longitude=interp_lon,
                            altitude_meters=interp_alt,
                            heading_degrees=before.heading_degrees,
                            precision_level="INTERPOLATED_TELEMETRY",
                            source_type=source_type,
                            recorded_at=before.recorded_at,
                        )

    # 3. Mission-level fallback (explicitly tagged, never disguised as frame GPS)
    if mission_base_lat is not None and mission_base_lon is not None:
        return AssociatedLocation(
            frame_index=frame_index,
            latitude=mission_base_lat,
            longitude=mission_base_lon,
            altitude_meters=None,
            heading_degrees=None,
            precision_level="MISSION_FALLBACK",
            source_type="mission_base",
            recorded_at=None,
        )

    # 4. Unavailable
    return AssociatedLocation(
        frame_index=frame_index,
        latitude=None,
        longitude=None,
        altitude_meters=None,
        heading_degrees=None,
        precision_level="UNAVAILABLE",
        source_type="none",
        recorded_at=None,
    )


def associate_media_frames_with_telemetry(
    media: UploadedMedia,
    frames_info: List[ExtractedFrameInfo],
    telemetry_records: List[TelemetryRecordSchema],
    source_type: str,
    db: Session,
) -> int:
    """Idempotently replace and persist telemetry-derived DetectionLocation rows for extracted frames."""
    mission = db.get(Mission, media.mission_id)

    db.execute(
        delete(DetectionLocation).where(
            DetectionLocation.media_id == media.id,
            DetectionLocation.source_type != "exif",
        )
    )

    associated_count = 0
    for frame in frames_info:
        loc = associate_timestamp_with_telemetry(
            frame_index=frame.frame_index,
            target_timestamp_seconds=frame.timestamp_seconds,
            telemetry_records=telemetry_records,
            source_type=source_type,
            mission_base_lat=mission.base_latitude if mission else None,
            mission_base_lon=mission.base_longitude if mission else None,
        )
        db.add(
            DetectionLocation(
                media_id=media.id,
                frame_index=loc.frame_index,
                latitude=loc.latitude,
                longitude=loc.longitude,
                altitude_meters=loc.altitude_meters,
                heading_degrees=loc.heading_degrees,
                precision_level=loc.precision_level,
                source_type=loc.source_type,
                recorded_at=loc.recorded_at,
            )
        )
        associated_count += 1

    return associated_count
