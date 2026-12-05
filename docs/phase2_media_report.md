# Phase 2 Media, Frame Extraction, EXIF & Telemetry Report — AeroResQ

**Phase:** Phase 2 — Media Management, Video Frame Extraction, EXIF GPS & Drone Telemetry Processing  
**Status:** Complete (Verified)

---

## 1. Implemented Features

1. **Mission Media Upload & Listing:** Implemented `POST /api/v1/missions/{mission_id}/media` and `GET /api/v1/missions/{mission_id}/media` with mission isolation, chunked streaming upload, SHA-256 checksums, and sanitized relative `storage_key` responses.
2. **Metadata Extraction:** Extracted image dimensions, EXIF timestamps, camera make/model, and EXIF GPS via Pillow/`exifread`; extracted video dimensions, FPS, total frames, duration, and codec via OpenCV and optional FFprobe.
3. **Video Frame Extraction & Retrieval:** Implemented `POST /api/v1/media/{media_id}/extract-frames`, `GET /api/v1/media/{media_id}/frames`, and `GET /api/v1/media/{media_id}/frames/{frame_index}` with zero-indexed deterministic JPEG frames and `manifest.json`.
4. **EXIF GPS Extraction:** DMS-to-decimal conversion with N/S/E/W hemisphere handling, altitude extraction, range validation, and `EXACT_FRAME_GPS` vs. `UNAVAILABLE` tagging.
5. **Telemetry Parsing (SRT, CSV, JSON):** Implemented dedicated parsers that normalize records and report rejected rows/reasons without silently discarding errors.
6. **Timestamp-Based GPS Interpolation:** Implemented exact-match (`±0.25s`), bounded linear interpolation (`max_gap_seconds = 10.0s`), `MISSION_FALLBACK`, and `UNAVAILABLE` precision tracking—with zero extrapolation and zero `(0,0)` fallbacks.

---

## 2. Final Directory Tree (Backend Additions & Existing Modules)

```text
backend/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── app/
│   ├── main.py
│   ├── api/routes/
│   │   ├── frames.py
│   │   ├── health.py
│   │   ├── media.py
│   │   ├── missions.py
│   │   └── telemetry.py
│   ├── core/config.py
│   ├── db/
│   │   ├── base.py
│   │   ├── init_db.py
│   │   └── session.py
│   ├── models/ (7 ORM tables)
│   ├── schemas/
│   │   ├── frame.py
│   │   ├── media.py
│   │   ├── mission.py
│   │   └── telemetry.py
│   ├── services/
│   │   ├── exif_service.py
│   │   ├── file_validation_service.py
│   │   ├── frame_extraction_service.py
│   │   ├── geolocation_service.py
│   │   ├── media_service.py
│   │   ├── metadata_service.py
│   │   └── telemetry_service.py
│   └── utils/
│       ├── ffmpeg_utils.py
│       └── file_storage.py
└── tests/ (10 test modules, 37 tests total)
```

---

## 3. Dependencies and Versions

Added in Phase 2 (`backend/.venv` on Python `3.12.5`):
- `python-multipart`: `0.0.34`
- `opencv-python-headless`: `4.14.0.94` (installed without `opencv-python`)
- `Pillow`: `12.3.0`
- `exifread`: `3.5.1`
- `pandas`: `3.1.2`
- Transitive: `numpy 2.5.5`, `python-dateutil 4.0.0`, `tzdata 2026.6`

---

## 4. FFmpeg Detection Result

- `shutil.which("ffmpeg")` returned `None` on the current Windows environment (`ffmpeg_available: false` in `/api/v1/health`).
- When `extractor="ffmpeg"` is explicitly requested without FFmpeg on `PATH`, the API returns HTTP `503 Service Unavailable` with a clear diagnostic message.
- When `extractor="auto"` (default), frame extraction uses OpenCV streaming cleanly while remaining ready to use FFmpeg once installed on `PATH`.

---

## 5. API Endpoint List

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service and hardware readiness |
| `POST` / `GET` | `/api/v1/missions` | Create / list missions |
| `GET` / `DELETE` | `/api/v1/missions/{mission_id}` | Mission detail / cascade delete |
| `POST` / `GET` | `/api/v1/missions/{mission_id}/media` | Upload / list mission media |
| `POST` | `/api/v1/media/{media_id}/extract-frames` | Extract sampled video frames |
| `GET` | `/api/v1/media/{media_id}/frames` | List extracted frame metadata |
| `GET` | `/api/v1/media/{media_id}/frames/{frame_index}` | Retrieve extracted JPEG frame |
| `POST` | `/api/v1/media/{media_id}/telemetry` | Upload/parse SRT/CSV/JSON telemetry |
| `GET` | `/api/v1/media/{media_id}/locations` | List frame geolocation records |

---

## 6. Database Changes

Preserved all 7 Phase 1 tables, foreign keys, cascades, and indexes. Applied safe additive `ALTER TABLE` column migrations in `init_db.py` (without dropping existing data):
- `uploaded_media`: added `mime_type`, `sha256_checksum`, `total_frames`, `video_codec`, `camera_info`, `exif_timestamp` (all nullable).
- `detection_locations`: added `heading_degrees` (nullable).

---

## 7. Media Storage Design

- Files are stored outside publicly served directories under `backend/storage/missions/{mission_id}/{media_id}/`.
- Original filenames are sanitized (`Path.name`) and stored only as DB metadata; disk filenames use UUID-scoped `source.<ext>` and `frames/frame_000000.jpg`.
- API responses expose only relative `storage_key` strings, never absolute filesystem paths.

---

## 8. Frame Extraction Behavior

- Default interval: `2.0` seconds (`AERORESQ_DEFAULT_FRAME_INTERVAL_SECONDS`), rejecting `<= 0`.
- Streams frames sequentially via OpenCV/FFmpeg without loading full videos into RAM, releasing `cv2.VideoCapture` in `finally`.
- Blocks silent overwrites (`409 Conflict`) unless `overwrite=true` is explicitly passed.

---

## 9. EXIF GPS Behavior

- Converts DMS + hemisphere (`N`/`S`/`E`/`W`) to signed decimal degrees, validates `[-90, 90]` and `[-180, 180]`, and tags valid results as `EXACT_FRAME_GPS`.
- Missing or invalid EXIF GPS yields `latitude=null`, `longitude=null`, `precision_level="UNAVAILABLE"`.

---

## 10. Telemetry Parsing Behavior

- Supports `.srt` (DJI `GPS (lon, lat, alt)` and key-value blocks), `.csv` (configurable column mapping + aliases via `pandas`), and `.json` (`records` array or top-level list).
- Rejects out-of-range coordinates and malformed timestamps while returning `rejected_count` and per-record `rejections`.

---

## 11. GPS Interpolation Limitations

- Uses linear interpolation between surrounding telemetry points within `max_gap_seconds = 10.0s`, assuming constant drone velocity.
- Never extrapolates before the first or after the last telemetry timestamp, and never interpolates across gaps `> 10.0s`.
- Records represent the drone's capture position, not ground-projected target pixel coordinates.

---

## 12. Security Measures

- Extension, MIME type, and magic-byte header validation before acceptance.
- Streaming 1 MB chunked writes with `500 MB` configurable limit (`413 Content Too Large`).
- `Path.resolve().is_relative_to(storage_root)` path-traversal guard.
- Cleanup of partial files/directories on validation or DB failures.
- Subprocess calls use argument lists (`shell=False`).

---

## 13. Pytest Execution Summary

Executed `backend\.venv\Scripts\pytest.exe backend\tests -v`:
- **Collected:** 37
- **Passed:** 37
- **Failed:** 0
- **Duration:** 1.15s

---

## 14. Known Limitations

1. FFmpeg is not currently installed on Windows `PATH` (`ffmpeg_available: false`); OpenCV handles `.mp4` extraction in `auto` mode until FFmpeg is installed.
2. AI pipelines (Pipeline A & B) and frontend UI are not yet implemented (deferred to Phases 3–4).

---

## 15. Exact Commands to Start the Backend

```powershell
cd C:\Users\ariji\OneDrive\Desktop\CODE\projects\airoresq-ai-disaster-management\backend
.\.venv\Scripts\python.exe -m app.db.init_db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 16. Manual Verification Instructions

1. Start the backend and open `http://127.0.0.1:8000/docs`.
2. Call `POST /api/v1/missions` to create a mission.
3. Upload a `.jpg` (with or without EXIF GPS) or `.mp4` via `POST /api/v1/missions/{mission_id}/media`.
4. For video, call `POST /api/v1/media/{media_id}/extract-frames` and inspect frames via `GET /api/v1/media/{media_id}/frames/0`.
5. Optionally upload a `.srt`, `.csv`, or `.json` file via `POST /api/v1/media/{media_id}/telemetry` and verify `GET /api/v1/media/{media_id}/locations`.
