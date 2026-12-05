"""Telemetry parsing service for SRT, CSV, and JSON drone flight logs."""

from dataclasses import dataclass
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import re
from typing import Any, List, Optional

import pandas as pd

from app.schemas.telemetry import TelemetryRecordSchema, TelemetryRejection


@dataclass(frozen=True)
class ParsedTelemetryResult:
    """Result of parsing a telemetry file including valid records and rejections."""

    format: str
    valid_records: List[TelemetryRecordSchema]
    rejections: List[TelemetryRejection]
    raw_metadata_notes: List[str]


_SRT_TIME_PATTERN = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
)
_SRT_GPS_PAREN_PATTERN = re.compile(
    r"GPS\s*\(\s*([+-]?\d+(?:\.\d+)?)\s*,\s*([+-]?\d+(?:\.\d+)?)(?:\s*,\s*([+-]?\d+(?:\.\d+)?)\s*[mM]?)?\s*\)",
    re.IGNORECASE,
)
_SRT_KV_LAT_PATTERN = re.compile(r"\[?\s*(?:latitude|lat)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)\s*\]?", re.IGNORECASE)
_SRT_KV_LON_PATTERN = re.compile(r"\[?\s*(?:longitude|lon|lng)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)\s*\]?", re.IGNORECASE)
_SRT_KV_ALT_PATTERN = re.compile(r"\[?\s*(?:altitude|rel_alt|alt|H)\s*[:=]?\s*([+-]?\d+(?:\.\d+)?)\s*[mM]?\s*\]?", re.IGNORECASE)
_SRT_KV_HDG_PATTERN = re.compile(r"\[?\s*(?:heading|yaw|hdg)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)\s*\]?", re.IGNORECASE)


def _srt_hms_to_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + (int(ms) / 1000.0)


def _validate_coords(lat: Any, lon: Any) -> tuple[float, float]:
    lat_f = float(lat)
    lon_f = float(lon)
    if not (-90.0 <= lat_f <= 90.0):
        raise ValueError(f"Latitude {lat_f} out of range [-90, 90].")
    if not (-180.0 <= lon_f <= 180.0):
        raise ValueError(f"Longitude {lon_f} out of range [-180, 180].")
    return lat_f, lon_f


def _parse_raw_timestamp(raw_ts: Any) -> tuple[Optional[float], Optional[datetime]]:
    """Parse numeric seconds or ISO-8601 datetime without anchoring to row order."""
    if raw_ts is None or (isinstance(raw_ts, float) and pd.isna(raw_ts)):
        raise ValueError("Missing timestamp.")

    if isinstance(raw_ts, (int, float)):
        ts_val = float(raw_ts)
        if ts_val < 0:
            raise ValueError("Negative relative timestamp.")
        return ts_val, None

    text = str(raw_ts).strip()
    if not text:
        raise ValueError("Empty timestamp.")

    try:
        numeric = float(text)
        if numeric < 0:
            raise ValueError("Negative relative timestamp.")
        return numeric, None
    except ValueError:
        pass

    iso_text = text.replace("Z", "+00:00")
    dt = datetime.fromisoformat(iso_text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return None, dt


def _finalize_records(
    staged: List[tuple[Optional[float], Optional[datetime], float, float, Optional[float], Optional[float], str]],
) -> List[TelemetryRecordSchema]:
    """Normalize ISO-8601 timestamps relative to the earliest valid UTC timestamp and sort."""
    iso_datetimes = [item[1] for item in staged if item[1] is not None]
    earliest_dt = min(iso_datetimes) if iso_datetimes else None

    normalized: List[TelemetryRecordSchema] = []
    for raw_num, recorded_dt, lat_c, lon_c, alt_val, hdg_val, src_ref in staged:
        if recorded_dt is not None and earliest_dt is not None:
            rel_ts = round((recorded_dt - earliest_dt).total_seconds(), 4)
        else:
            rel_ts = float(raw_num or 0.0)

        normalized.append(
            TelemetryRecordSchema(
                timestamp_seconds=rel_ts,
                recorded_at=recorded_dt,
                latitude=lat_c,
                longitude=lon_c,
                altitude_meters=alt_val,
                heading_degrees=hdg_val,
                source_reference=src_ref,
            )
        )

    normalized.sort(key=lambda r: (r.timestamp_seconds, r.source_reference))
    return normalized


def parse_srt_telemetry(content: str, source_name: str = "telemetry.srt") -> ParsedTelemetryResult:
    """Parse SRT subtitle blocks and extract documented GPS patterns."""
    if not content.strip():
        return ParsedTelemetryResult(format="srt", valid_records=[], rejections=[], raw_metadata_notes=[])

    blocks = re.split(r"\r?\n\s*\r?\n", content.strip())
    valid_records: List[TelemetryRecordSchema] = []
    rejections: List[TelemetryRejection] = []
    raw_notes: List[str] = []

    for idx, block in enumerate(blocks, start=1):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2:
            rejections.append(TelemetryRejection(record_index=idx, reason="Malformed SRT block."))
            continue

        time_line = lines[1] if _SRT_TIME_PATTERN.search(lines[1]) else lines[0]
        time_match = _SRT_TIME_PATTERN.search(time_line)
        if not time_match:
            rejections.append(TelemetryRejection(record_index=idx, reason="Invalid or missing SRT timestamp range."))
            continue

        ts_seconds = _srt_hms_to_seconds(*time_match.groups()[:4])
        body = " ".join(lines[2:]) if time_line == lines[1] else " ".join(lines[1:])

        lat_val: Optional[float] = None
        lon_val: Optional[float] = None
        alt_val: Optional[float] = None
        hdg_val: Optional[float] = None

        gps_match = _SRT_GPS_PAREN_PATTERN.search(body)
        if gps_match:
            # DJI SRT format: GPS (longitude, latitude[, altitude])
            lon_val = float(gps_match.group(1))
            lat_val = float(gps_match.group(2))
            if gps_match.group(3) is not None:
                alt_val = float(gps_match.group(3))
        else:
            lat_m = _SRT_KV_LAT_PATTERN.search(body)
            lon_m = _SRT_KV_LON_PATTERN.search(body)
            if lat_m and lon_m:
                lat_val = float(lat_m.group(1))
                lon_val = float(lon_m.group(1))

        if lat_val is None or lon_val is None:
            raw_notes.append(body)
            rejections.append(TelemetryRejection(record_index=idx, reason="No GPS coordinates found in SRT block."))
            continue

        if alt_val is None:
            alt_m = _SRT_KV_ALT_PATTERN.search(body)
            if alt_m:
                alt_val = float(alt_m.group(1))

        hdg_m = _SRT_KV_HDG_PATTERN.search(body)
        if hdg_m:
            hdg_val = float(hdg_m.group(1)) % 360.0

        try:
            lat_c, lon_c = _validate_coords(lat_val, lon_val)
            valid_records.append(
                TelemetryRecordSchema(
                    timestamp_seconds=round(ts_seconds, 4),
                    latitude=lat_c,
                    longitude=lon_c,
                    altitude_meters=alt_val,
                    heading_degrees=hdg_val,
                    source_reference=f"{source_name}#block-{idx}",
                )
            )
        except ValueError as exc:
            rejections.append(TelemetryRejection(record_index=idx, reason=str(exc)))

    valid_records.sort(key=lambda r: (r.timestamp_seconds, r.source_reference))
    return ParsedTelemetryResult(
        format="srt",
        valid_records=valid_records,
        rejections=rejections,
        raw_metadata_notes=raw_notes,
    )


def parse_csv_telemetry(
    content: str,
    source_name: str = "telemetry.csv",
    column_mapping: Optional[dict[str, str]] = None,
) -> ParsedTelemetryResult:
    """Parse CSV flight telemetry with configurable column-name mapping."""
    if not content.strip():
        return ParsedTelemetryResult(format="csv", valid_records=[], rejections=[], raw_metadata_notes=[])

    try:
        df = pd.read_csv(StringIO(content))
    except Exception as exc:
        raise ValueError(f"Malformed CSV telemetry file: {exc}") from exc

    if df.empty:
        return ParsedTelemetryResult(format="csv", valid_records=[], rejections=[], raw_metadata_notes=[])

    normalized_cols = {str(col).strip().lower(): str(col) for col in df.columns}
    mapping = column_mapping or {}

    def _resolve_col(target: str, aliases: List[str]) -> Optional[str]:
        if target in mapping:
            req = mapping[target].strip().lower()
            return normalized_cols.get(req)
        for alias in aliases:
            if alias in normalized_cols:
                return normalized_cols[alias]
        return None

    ts_col = _resolve_col("timestamp", ["timestamp_seconds", "timestamp", "time_sec", "time", "datetime"])
    lat_col = _resolve_col("latitude", ["latitude", "lat", "gps_lat"])
    lon_col = _resolve_col("longitude", ["longitude", "lon", "lng", "long", "gps_lon"])
    alt_col = _resolve_col("altitude", ["altitude_meters", "altitude", "alt", "rel_alt", "height"])
    hdg_col = _resolve_col("heading", ["heading_degrees", "heading", "yaw", "hdg"])

    if not ts_col or not lat_col or not lon_col:
        raise ValueError(
            "CSV telemetry must contain identifiable timestamp, latitude, and longitude columns."
        )

    staged: List[tuple[Optional[float], Optional[datetime], float, float, Optional[float], Optional[float], str]] = []
    rejections: List[TelemetryRejection] = []

    for row_idx, row in df.iterrows():
        record_num = int(row_idx) + 1
        try:
            raw_num, recorded_dt = _parse_raw_timestamp(row[ts_col])
            lat_c, lon_c = _validate_coords(row[lat_col], row[lon_col])
            alt_val = float(row[alt_col]) if alt_col and pd.notna(row[alt_col]) else None
            hdg_val = float(row[hdg_col]) % 360.0 if hdg_col and pd.notna(row[hdg_col]) else None
            staged.append(
                (raw_num, recorded_dt, lat_c, lon_c, alt_val, hdg_val, f"{source_name}#row-{record_num}")
            )
        except Exception as exc:
            rejections.append(TelemetryRejection(record_index=record_num, reason=str(exc)))

    return ParsedTelemetryResult(
        format="csv",
        valid_records=_finalize_records(staged),
        rejections=rejections,
        raw_metadata_notes=[],
    )


def parse_json_telemetry(content: str, source_name: str = "telemetry.json") -> ParsedTelemetryResult:
    """Parse JSON telemetry array or {'records': [...]} structure."""
    if not content.strip():
        return ParsedTelemetryResult(format="json", valid_records=[], rejections=[], raw_metadata_notes=[])

    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON telemetry file: {exc}") from exc

    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        items = payload["records"]
    elif isinstance(payload, list):
        items = payload
    else:
        raise ValueError("JSON telemetry must be a list of records or an object with a 'records' list.")

    staged: List[tuple[Optional[float], Optional[datetime], float, float, Optional[float], Optional[float], str]] = []
    rejections: List[TelemetryRejection] = []

    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            rejections.append(TelemetryRejection(record_index=idx, reason="Record is not a JSON object."))
            continue
        raw_ts = item.get("timestamp_seconds", item.get("timestamp"))
        raw_lat = item.get("latitude", item.get("lat"))
        raw_lon = item.get("longitude", item.get("lon"))
        if raw_lat is None or raw_lon is None:
            rejections.append(TelemetryRejection(record_index=idx, reason="Missing latitude or longitude."))
            continue
        try:
            raw_num, recorded_dt = _parse_raw_timestamp(raw_ts)
            lat_c, lon_c = _validate_coords(raw_lat, raw_lon)
            raw_alt = item.get("altitude_meters", item.get("altitude"))
            raw_hdg = item.get("heading_degrees", item.get("heading"))
            alt_val = float(raw_alt) if raw_alt is not None else None
            hdg_val = float(raw_hdg) % 360.0 if raw_hdg is not None else None
            staged.append(
                (raw_num, recorded_dt, lat_c, lon_c, alt_val, hdg_val, f"{source_name}#item-{idx}")
            )
        except Exception as exc:
            rejections.append(TelemetryRejection(record_index=idx, reason=str(exc)))

    return ParsedTelemetryResult(
        format="json",
        valid_records=_finalize_records(staged),
        rejections=rejections,
        raw_metadata_notes=[],
    )


def parse_telemetry_file(
    file_path: Path,
    file_format: Optional[str] = None,
    column_mapping: Optional[dict[str, str]] = None,
) -> ParsedTelemetryResult:
    """Dispatch telemetry parsing based on file extension or explicit format."""
    fmt = (file_format or file_path.suffix.lstrip(".")).lower().strip()
    content = file_path.read_text(encoding="utf-8", errors="replace")
    if fmt == "srt":
        return parse_srt_telemetry(content, source_name=file_path.name)
    if fmt == "csv":
        return parse_csv_telemetry(content, source_name=file_path.name, column_mapping=column_mapping)
    if fmt == "json":
        return parse_json_telemetry(content, source_name=file_path.name)
    raise ValueError(f"Unsupported telemetry format '{fmt}'. Supported: srt, csv, json.")
