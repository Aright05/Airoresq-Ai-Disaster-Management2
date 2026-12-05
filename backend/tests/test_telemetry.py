"""Tests for SRT, CSV, and JSON drone telemetry parsers."""

import pytest

from app.services.telemetry_service import (
    parse_csv_telemetry,
    parse_json_telemetry,
    parse_srt_telemetry,
)


def test_valid_srt_parsing_and_missing_gps_block() -> None:
    """Verify valid SRT blocks parse and non-GPS blocks are reported in rejections."""
    srt = """1
00:00:00,000 --> 00:00:01,000
GPS (80.2707, 13.0827, 45.5M), H 45m

2
00:00:01,000 --> 00:00:02,000
Camera settings ISO 100 shutter 1/500

3
00:00:02,000 --> 00:00:03,000
[latitude: 13.0830] [longitude: 80.2710] [rel_alt: 46.0] [yaw: 90]
"""
    res = parse_srt_telemetry(srt)
    assert res.format == "srt"
    assert len(res.valid_records) == 2
    assert len(res.rejections) == 1
    assert res.valid_records[0].latitude == 13.0827
    assert res.valid_records[0].longitude == 80.2707
    assert res.valid_records[1].heading_degrees == 90.0


def test_valid_csv_parsing_with_rejections_and_midnight_iso() -> None:
    """Verify CSV parsing handles column variations, midnight rollover, and invalid rows."""
    csv_data = """timestamp,lat,lon,alt
2026-12-03T23:59:58Z,13.0800,80.2700,50.0
2026-12-04T00:00:02Z,13.0810,80.2710,51.0
2026-12-04T00:00:04Z,95.0000,80.2720,52.0
bad-ts,13.0820,80.2720,53.0
"""
    res = parse_csv_telemetry(csv_data)
    assert res.format == "csv"
    assert len(res.valid_records) == 2
    assert res.valid_records[0].timestamp_seconds == 0.0
    assert res.valid_records[1].timestamp_seconds == 4.0  # Midnight transition handled
    assert len(res.rejections) == 2


def test_valid_json_and_invalid_records() -> None:
    """Verify JSON telemetry validates every record and reports invalid ones."""
    json_data = """{
  "records": [
    {"timestamp_seconds": 0.0, "latitude": 13.08, "longitude": 80.27, "altitude_meters": 30.0},
    {"timestamp_seconds": 2.0, "latitude": 13.09, "longitude": 200.0},
    {"timestamp_seconds": -1.0, "latitude": 13.09, "longitude": 80.28}
  ]
}"""
    res = parse_json_telemetry(json_data)
    assert res.format == "json"
    assert len(res.valid_records) == 1
    assert len(res.rejections) == 2


def test_empty_and_malformed_telemetry() -> None:
    """Verify empty telemetry returns 0 records and malformed files raise ValueError."""
    assert parse_srt_telemetry("").valid_records == []
    assert parse_csv_telemetry("").valid_records == []
    assert parse_json_telemetry("").valid_records == []

    with pytest.raises(ValueError):
        parse_json_telemetry("{not valid json")

    with pytest.raises(ValueError):
        parse_csv_telemetry("col_a,col_b\n1,2\n")


def test_unsorted_iso8601_and_timezone_normalization() -> None:
    """Verify reverse-ordered, shuffled, mixed-offset, and duplicate ISO-8601 records normalize cleanly."""
    # Reverse-ordered + mixed Z and +05:30 offsets (2026-12-04T05:30:04+05:30 == 2026-12-04T00:00:04Z)
    csv_reverse = """timestamp,latitude,longitude
2026-12-04T05:30:04+05:30,13.0840,80.2740
2026-12-04T00:00:02Z,13.0820,80.2720
2026-12-04T00:00:00Z,13.0800,80.2700
"""
    res_rev = parse_csv_telemetry(csv_reverse)
    assert len(res_rev.valid_records) == 3
    assert len(res_rev.rejections) == 0
    assert [r.timestamp_seconds for r in res_rev.valid_records] == [0.0, 2.0, 4.0]
    assert res_rev.valid_records[0].latitude == 13.0800
    assert res_rev.valid_records[2].latitude == 13.0840

    # Shuffled JSON with equivalent timestamps in different offsets + duplicate + invalid timestamp
    json_shuffled = """[
  {"timestamp": "2026-12-04T00:00:05Z", "latitude": 13.085, "longitude": 80.275},
  {"timestamp": "2026-12-04T05:30:00+05:30", "latitude": 13.080, "longitude": 80.270},
  {"timestamp": "2026-12-04T00:00:00Z", "latitude": 13.081, "longitude": 80.271},
  {"timestamp": "not-a-timestamp", "latitude": 13.082, "longitude": 80.272},
  {"timestamp": "2026-12-04T00:00:02Z", "latitude": 13.083, "longitude": 80.273}
]"""
    res_json = parse_json_telemetry(json_shuffled)
    assert len(res_json.valid_records) == 4
    assert len(res_json.rejections) == 1
    assert [r.timestamp_seconds for r in res_json.valid_records] == [0.0, 0.0, 2.0, 5.0]
    # Duplicate timestamps preserve deterministic source_reference ordering
    assert res_json.valid_records[0].source_reference == "telemetry.json#item-2"
    assert res_json.valid_records[1].source_reference == "telemetry.json#item-3"


def test_numeric_relative_timestamps_sorted_deterministically() -> None:
    """Verify unsorted numeric relative timestamps sort cleanly."""
    csv_num = """timestamp_seconds,lat,lon
4.0,13.084,80.274
0.0,13.080,80.270
2.0,13.082,80.272
"""
    res = parse_csv_telemetry(csv_num)
    assert [r.timestamp_seconds for r in res.valid_records] == [0.0, 2.0, 4.0]

