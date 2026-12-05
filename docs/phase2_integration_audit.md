# Phase 2 Integration & Data-Integrity Audit — AeroResQ

**Audit Type:** Read-Only Code, Schema, Security & Test Audit  
**Scope:** Phase 1 + Phase 2 Backend (`backend/`)  
**Overall Readiness Assessment:** **PARTIAL (Conditionally Ready for Phase 3 after 3 targeted fixes)**

---

## 1. Executive Summary

The Phase 2 implementation cleanly preserves the Phase 1 modular monolith architecture, SQLite foreign-key/WAL configuration, and all 7 database tables. Core upload validation, chunked streaming, SHA-256 hashing, OpenCV video frame extraction, EXIF DMS-to-decimal conversion, SRT/CSV/JSON telemetry parsing, and bounded linear GPS interpolation are implemented without fabricated coordinates or `(0,0)` fallbacks.

However, the read-only audit identified **three medium-severity integration/lifecycle gaps** and **several missing end-to-end tests** that should be addressed before or at the start of Phase 3:
1. `DELETE /api/v1/missions/{mission_id}` cascades DB rows but leaves orphan files on disk in `backend/storage/missions/{mission_id}/`.
2. Uploading telemetry (`POST /media/{id}/telemetry`) *before* running `extract-frames` produces `0` `DetectionLocation` rows, and subsequent `extract-frames` does not trigger telemetry association.
3. Unsorted ISO-8601 telemetry logs where a later row precedes the first row's timestamp are rejected instead of sorted first.

---

## 2. Files Inspected

- **Database & Config:** `backend/app/core/config.py`, `backend/app/db/session.py`, `backend/app/db/init_db.py`, `backend/app/models/*.py` (all 7 models)
- **Routes:** `backend/app/main.py`, `backend/app/api/routes/health.py`, `backend/app/api/routes/missions.py`, `backend/app/api/routes/media.py`, `backend/app/api/routes/frames.py`, `backend/app/api/routes/telemetry.py`
- **Services & Utils:** `backend/app/services/file_validation_service.py`, `backend/app/services/media_service.py`, `backend/app/services/metadata_service.py`, `backend/app/services/frame_extraction_service.py`, `backend/app/services/exif_service.py`, `backend/app/services/telemetry_service.py`, `backend/app/services/geolocation_service.py`, `backend/app/utils/file_storage.py`, `backend/app/utils/ffmpeg_utils.py`
- **Tests:** All 10 test files in `backend/tests/` (50 tests total: 13 Phase 1 + 37 Phase 2)

---

## 3. Audit Results Summary (A–E)

| Audit Area | Status | Key Observation |
| :--- | :--- | :--- |
| **A. Database Migration Safety** | **PASS** | `init_db.py` checks `inspector.get_columns()` before `ALTER TABLE ADD COLUMN`; WAL & FK PRAGMAs intact; Phase 1 CRUD unaffected. |
| **B. Telemetry & Geolocation Integrity** | **PARTIAL** | Interpolation bounds (`max_gap=10.0s`, no extrapolation, `null` missing GPS, precision tags) are sound; however, uploading telemetry before frame extraction yields 0 locations, and unsorted ISO logs reject earlier rows. |
| **C. File Security & Cleanup** | **PARTIAL** | Path traversal, magic-byte checks, 500 MB streaming limit, and upload-failure cleanup work well; however, `/telemetry` reads full file into memory without streaming size check, and concurrent `/extract-frames` calls lack a lock. |
| **D. API & Database Consistency** | **PARTIAL** | Mission scoping, 404s, manifest matching, and sanitized paths are consistent; however, `DELETE /missions/{id}` leaves orphan files in `storage/missions/{id}/`. |
| **E. Test Quality** | **PARTIAL** | Core upload, extraction, EXIF, and parsers use real generated media/data; however, HTTP routes `/media/{id}/telemetry` and `/media/{id}/locations`, repeated `init_db()`, and failure-cleanup disk assertions lack tests. |

---

## 4. Detailed Findings & Issues

### Medium Severity
1. **Orphan Storage Files on Mission Delete (`app/api/routes/missions.py`):**  
   `delete_mission` deletes the `Mission` row (cascading all child DB rows), but does not remove `backend/storage/missions/{mission_id}/` from disk.
2. **Order-Dependent Telemetry Association (`app/api/routes/telemetry.py` & `frame_extraction_service.py`):**  
   `upload_and_associate_telemetry` iterates over `list_extracted_frames(...)`. If a user uploads `.srt`/`.csv`/`.json` telemetry *before* calling `extract-frames`, `associated_locations_count` is `0`, and running `extract-frames` afterward does not re-run association.
3. **Unsorted ISO-8601 Telemetry Anchor (`app/services/telemetry_service.py`):**  
   `_parse_timestamp_value` anchors `t=0.0` to the *first* encountered ISO timestamp. If a CSV/JSON log is not pre-sorted chronologically, rows earlier than row 1 raise `ValueError("Timestamp precedes initial telemetry anchor.")` and are rejected.

### Low Severity
4. **Telemetry Upload Memory Bound (`app/api/routes/telemetry.py`):**  
   `await file.read()` reads the entire telemetry file into memory without enforcing `settings.max_upload_size_bytes`.
5. **Concurrent Frame Extraction Race (`app/services/frame_extraction_service.py`):**  
   Two simultaneous `POST /media/{id}/extract-frames` requests for the same `media_id` could pass the `existing_frames` check concurrently without a per-media lock.
6. **FFmpeg Subprocess Mode Untested (`app/services/frame_extraction_service.py`):**  
   FFmpeg is not installed on the current Windows `PATH`, so `_extract_with_ffmpeg` has not been executed against a real FFmpeg binary (status: **NOT VERIFIED**).

---

## 5. Audit E — Test Quality & Missing Coverage

### What Is Genuinely Exercised (37 Phase 2 + 13 Phase 1 = 50 Tests)
- **Database (`test_database.py`):** Real SQLite file, `PRAGMA foreign_keys` & `WAL` checks, `IntegrityError` on orphan inserts, cascade delete, and `SET NULL` on `DetectionLocation` delete.
- **Media Upload & Listing (`test_media_upload.py`, `test_media_listing.py`):** Real `PIL` PNG/JPEG and `cv2.VideoWriter` MP4 uploads, SHA-256 verification, signature mismatch, `413` size limit, `415` MIME/extension, and mission isolation.
- **Frame Extraction (`test_frame_extraction.py`):** Real OpenCV extraction on generated MP4, zero-indexed numbering, `409` overwrite block, `400` corrupt video, `404` missing frame. (Missing FFmpeg `503` test uses `monkeypatch` on `is_ffmpeg_available`.)
- **EXIF (`test_exif.py`):** Real JPEG files with Pillow `IFDRational` GPS IFD tags parsed by `exifread`.
- **Telemetry & Geolocation (`test_telemetry.py`, `test_geolocation.py`):** Real SRT/CSV/JSON parsing and unit-tested interpolation/gap/extrapolation logic.

### Missing Test Coverage
1. **Repeated `init_db()` & Phase 1→2 Migration Preservation:** No test populates a Phase 1 schema, runs `init_db()` twice, and verifies existing rows survive.
2. **Telemetry HTTP Endpoints:** `POST /api/v1/media/{media_id}/telemetry` and `GET /api/v1/media/{media_id}/locations` have no `TestClient` integration tests.
3. **Upload Failure Cleanup:** No test explicitly asserts `storage/` contains zero leftover files after a failed signature check or simulated DB commit failure.
4. **Mission Delete Disk Cleanup:** No test verifies `storage/missions/{mission_id}` is removed when a mission is deleted.
5. **Interpolation Boundary Conditions:** Exact `gap == 10.0s` vs. `10.01s`, and `target == first_ts` / `target == last_ts` boundary tests.
6. **Real FFmpeg Extraction:** Not verified because FFmpeg is absent from Windows `PATH`.

---

## 6. Recommended Fixes (Priority Order)

1. **[P1 — Medium]** In `missions.py` (`delete_mission`), call `safe_remove_path(resolve_storage_path(f"missions/{mission_id}"))` after `db.commit()` so deleted missions do not leave orphan files on disk.
2. **[P2 — Medium]** In `frame_extraction_service.py` (or a shared helper), if `media.telemetry_path` already exists when `extract_video_frames` finishes, automatically run telemetry-to-frame geolocation association so upload order does not matter.
3. **[P3 — Medium]** In `telemetry_service.py`, parse ISO-8601 timestamps into UTC `datetime` first, sort valid records chronologically, and compute `timestamp_seconds` relative to `min(recorded_at)` so unsorted logs are handled cleanly.
4. **[P4 — Medium]** Add integration tests for `POST /media/{id}/telemetry`, `GET /media/{id}/locations`, repeated `init_db()`, upload-failure disk cleanup, and interpolation boundary values (`gap == 10.0s`).
5. **[P5 — Low]** Add a streaming size guard to `POST /media/{id}/telemetry` and a lightweight per-media lock (or DB status guard) for frame extraction.

---

## 7. Final Readiness Assessment

**Verdict: PARTIAL — Ready for Phase 3 after addressing P1–P4.**  
The core architecture, security boundaries, and data-integrity guarantees (no fabricated coordinates, no `(0,0)` fallbacks, strict relative storage keys) are solid. Resolving the three medium findings (orphan disk cleanup on mission delete, telemetry/extraction order independence, and unsorted ISO timestamp anchoring) and adding the missing telemetry endpoint tests will make the Phase 2 foundation fully production-clean for Phase 3 AI pipeline integration.
