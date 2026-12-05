"""Tests for timestamp-based GPS association and linear interpolation."""

from app.schemas.telemetry import TelemetryRecordSchema
from app.services.geolocation_service import associate_timestamp_with_telemetry


def _sample_records() -> list[TelemetryRecordSchema]:
    return [
        TelemetryRecordSchema(
            timestamp_seconds=0.0,
            latitude=10.0,
            longitude=20.0,
            altitude_meters=50.0,
            source_reference="test#1",
        ),
        TelemetryRecordSchema(
            timestamp_seconds=4.0,
            latitude=10.004,
            longitude=20.008,
            altitude_meters=54.0,
            source_reference="test#2",
        ),
        TelemetryRecordSchema(
            timestamp_seconds=25.0,  # 21s gap (> 10s default max gap)
            latitude=10.025,
            longitude=20.050,
            altitude_meters=60.0,
            source_reference="test#3",
        ),
    ]


def test_exact_timestamp_association() -> None:
    """Verify exact timestamp match returns EXACT_FRAME_GPS."""
    loc = associate_timestamp_with_telemetry(
        frame_index=0,
        target_timestamp_seconds=0.1,
        telemetry_records=_sample_records(),
        source_type="srt_log",
    )
    assert loc.precision_level == "EXACT_FRAME_GPS"
    assert loc.latitude == 10.0
    assert loc.longitude == 20.0


def test_valid_linear_interpolation() -> None:
    """Verify midpoint timestamp between 0s and 4s interpolates linearly."""
    loc = associate_timestamp_with_telemetry(
        frame_index=1,
        target_timestamp_seconds=2.0,
        telemetry_records=_sample_records(),
        source_type="csv_log",
    )
    assert loc.precision_level == "INTERPOLATED_TELEMETRY"
    assert loc.latitude == 10.002
    assert loc.longitude == 20.004
    assert loc.altitude_meters == 52.0


def test_large_gap_does_not_interpolate() -> None:
    """Verify timestamps inside a >10s telemetry gap are not interpolated."""
    loc = associate_timestamp_with_telemetry(
        frame_index=5,
        target_timestamp_seconds=12.0,
        telemetry_records=_sample_records(),
        source_type="csv_log",
        max_gap_seconds=10.0,
    )
    assert loc.precision_level == "UNAVAILABLE"
    assert loc.latitude is None
    assert loc.longitude is None


def test_no_extrapolation_outside_telemetry_bounds() -> None:
    """Verify timestamps beyond last telemetry entry do not extrapolate."""
    loc = associate_timestamp_with_telemetry(
        frame_index=10,
        target_timestamp_seconds=30.0,
        telemetry_records=_sample_records(),
        source_type="json_log",
    )
    assert loc.precision_level == "UNAVAILABLE"
    assert loc.latitude is None
    assert loc.longitude is None


def test_mission_fallback_only_used_when_available() -> None:
    """Verify mission coordinates are explicitly tagged as MISSION_FALLBACK."""
    loc = associate_timestamp_with_telemetry(
        frame_index=0,
        target_timestamp_seconds=5.0,
        telemetry_records=[],
        source_type="none",
        mission_base_lat=13.0827,
        mission_base_lon=80.2707,
    )
    assert loc.precision_level == "MISSION_FALLBACK"
    assert loc.latitude == 13.0827
    assert loc.longitude == 80.2707


def test_interpolation_boundary_conditions() -> None:
    """Verify exact gap=10.0s vs 10.01s, exact endpoints, and before/after bounds."""
    records = [
        TelemetryRecordSchema(
            timestamp_seconds=10.0,
            latitude=10.0,
            longitude=20.0,
            source_reference="b#1",
        ),
        TelemetryRecordSchema(
            timestamp_seconds=20.0,  # gap == 10.0s
            latitude=10.01,
            longitude=20.02,
            source_reference="b#2",
        ),
        TelemetryRecordSchema(
            timestamp_seconds=30.01,  # gap == 10.01s
            latitude=10.02,
            longitude=20.04,
            source_reference="b#3",
        ),
    ]

    # Exactly at first and last timestamps -> EXACT_FRAME_GPS
    at_first = associate_timestamp_with_telemetry(0, 10.0, records, "csv_log")
    assert at_first.precision_level == "EXACT_FRAME_GPS"
    assert at_first.latitude == 10.0

    at_last = associate_timestamp_with_telemetry(1, 30.01, records, "csv_log")
    assert at_last.precision_level == "EXACT_FRAME_GPS"
    assert at_last.latitude == 10.02

    # Gap == 10.0s -> allowed
    gap_ok = associate_timestamp_with_telemetry(2, 15.0, records, "csv_log", max_gap_seconds=10.0)
    assert gap_ok.precision_level == "INTERPOLATED_TELEMETRY"
    assert gap_ok.latitude == 10.005

    # Gap == 10.01s -> disallowed
    gap_too_big = associate_timestamp_with_telemetry(3, 25.0, records, "csv_log", max_gap_seconds=10.0)
    assert gap_too_big.precision_level == "UNAVAILABLE"
    assert gap_too_big.latitude is None

    # Before first and after last -> UNAVAILABLE (no extrapolation)
    before = associate_timestamp_with_telemetry(4, 5.0, records, "csv_log")
    after = associate_timestamp_with_telemetry(5, 35.0, records, "csv_log")
    assert before.precision_level == "UNAVAILABLE" and before.latitude is None
    assert after.precision_level == "UNAVAILABLE" and after.latitude is None

