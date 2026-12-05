# Phase 2.1 Integration Fixes & Regression Report — AeroResQ

**Phase:** Phase 2.1 — Integration Fixes, Data Integrity & Regression Tests  
**Status:** Complete (49/49 Pytest assertions passed; see Section 13 & 15 for `pip check` and Windows teardown notes)

---

## 1. Executive Summary

All targeted findings (P1–P5) from the Phase 2 Integration & Data-Integrity Audit have been resolved without altering the 7-table SQLite schema, existing API contracts, or Phase 1/2 features:
- **P1:** `DELETE /api/v1/missions/{mission_id}` now removes `backend/storage/missions/{mission_id}/` after committing the DB cascade delete.
- **P2:** Telemetry-to-frame geolocation association is now idempotent and order-independent across both Workflow A (telemetry first) and Workflow B (frames first).
- **P3:** ISO-8601 telemetry logs are parsed into UTC `datetime`s, sorted chronologically, and normalized relative to the earliest valid timestamp, handling reverse-ordered, shuffled, mixed-offset, and duplicate timestamps.
- **P4:** Added 12 new integration and regression tests covering telemetry HTTP routes, Phase 1→2 DB migration idempotency, upload failure cleanup, and interpolation boundaries.
- **P5:** Added chunked streaming size enforcement (`413 Content Too Large`) to `POST /media/{id}/telemetry` and a process-local per-media `threading.Lock` guard to `extract_video_frames`.

---

## 2. Original Audit Findings & 3. Root Causes

| Priority | Audit Finding | Root Cause |
| :--- | :--- | :--- |
| **P1 (Medium)** | Mission delete left orphan files in `storage/missions/{id}/`. | `missions.py` was written in Phase 1 before `storage/` existed and only ran `db.delete(mission)`. |
| **P2 (Medium)** | Uploading telemetry before `extract-frames` yielded 0 `DetectionLocation` rows. | `extract_video_frames` did not check `media.telemetry_path` to run geolocation association after extraction. |
| **P3 (Medium)** | Unsorted ISO-8601 telemetry rows preceding row 1 were rejected. | `_parse_timestamp_value` anchored `t=0.0` to the first row encountered instead of sorting chronologically first. |
| **P4 (Medium)** | Missing integration tests for telemetry endpoints, DB migration, cleanup, and boundaries. | Phase 2 tests covered unit services for telemetry/geolocation rather than full `TestClient` HTTP flows. |
| **P5 (Low)** | `/telemetry` used unrestricted `await file.read()`, and `/extract-frames` lacked a per-media lock. | No chunked streaming loop on telemetry upload; no concurrency guard around `frames_dir` writes. |

---

## 4. Files Modified & Created

### Backend Code Modified
- `backend/app/api/routes/missions.py` (P1 disk cleanup after DB commit)
- `backend/app/services/geolocation_service.py` (P2 reusable `associate_media_frames_with_telemetry`)
- `backend/app/services/frame_extraction_service.py` (P2 post-extraction telemetry sync + P5 `_acquire_media_lock`)
- `backend/app/services/telemetry_service.py` (P3 chronological ISO-8601 UTC normalization & deterministic sorting)
- `backend/app/api/routes/telemetry.py` (P5 chunked streaming size limit & temp-file cleanup + P2 service call)

### Tests Modified & Created
- `backend/tests/test_missions.py` (+2 tests)
- `backend/tests/test_database.py` (+1 migration idempotency test)
- `backend/tests/test_media_upload.py` (+1 failure-cleanup test)
- `backend/tests/test_geolocation.py` (+1 boundary test)
- `backend/tests/test_telemetry.py` (+2 unsorted ISO-8601 & numeric sorting tests)
- `backend/tests/test_frame_extraction.py` (+1 concurrent extraction test)
- `backend/tests/test_telemetry_api.py` (new file, +4 integration tests)

---

## 5. Implementation Details

- **P1:** After `db.delete(mission)` and `db.commit()`, `delete_mission` resolves `missions/{resolved_id}` via `resolve_storage_path`, verifies it is not the `missions` root, and calls `shutil.rmtree` inside `try ... except (OSError, ValueError)` so DB deletion is never rolled back and internal paths are never leaked if disk cleanup fails.
- **P2:** `associate_media_frames_with_telemetry` deletes prior non-EXIF `DetectionLocation` rows for `media.id` and inserts fresh rows for all extracted frames. Both `POST /media/{id}/telemetry` and `extract_video_frames` (when `media.telemetry_path` exists) invoke it.
- **P3:** `_parse_raw_timestamp` converts ISO-8601 strings (`Z` or `+HH:MM`/`-HH:MM`) to UTC `datetime`; `_finalize_records` anchors `timestamp_seconds` to `min(recorded_at)` and sorts by `(timestamp_seconds, source_reference)` so duplicate timestamps remain deterministic.
- **P5:** `/telemetry` streams 1 MB chunks to `telemetry{ext}.tmp`, aborts with `413` if `max_upload_size_bytes` is exceeded, and removes `.tmp` on any error. `extract_video_frames` uses a refcounted process-local `_MEDIA_LOCKS` dictionary (single-process only; not distributed across multiple worker processes).

---

## 6. New Tests Added (12 New Tests; 49 Total)

- `test_delete_mission_cleans_up_only_its_storage_directory`
- `test_delete_mission_without_storage_directory_succeeds`
- `test_phase1_to_phase2_migration_preserves_rows_and_is_idempotent`
- `test_failed_upload_cleans_up_storage_and_preserves_other_missions`
- `test_interpolation_boundary_conditions` (`gap=10.0s` vs `10.01s`, exact endpoints, before/after bounds)
- `test_unsorted_iso8601_and_timezone_normalization`
- `test_numeric_relative_timestamps_sorted_deterministically`
- `test_concurrent_frame_extraction_same_media_guarded`
- `test_workflow_a_telemetry_before_frame_extraction`
- `test_workflow_b_extract_then_telemetry_and_idempotency`
- `test_telemetry_endpoint_errors_and_isolation`
- `test_telemetry_upload_size_limit_and_cleanup`

---

## 7. Exact Test Command & Actual Results

Command:
```powershell
backend\.venv\Scripts\pytest.exe backend\tests -v
```
Result:
- **Collected:** 49
- **Passed:** 49
- **Failed:** 0
- **Warnings:** 1 (`StarletteDeprecationWarning` for `httpx` with `starlette.testclient`)
- **Process Exit Note:** Pytest reported `49 passed, 1 warning in 1.75s`, followed by Windows teardown exit code `-1073741816` (`0xC0000008`) on interpreter exit (see Section 13 regarding `cp314` wheels in the `3.12.5` venv).

---

## 8–12. Verification Status Matrix

| Check | Status | Details |
| :--- | :--- | :--- |
| **8. Database Migration Verification** | **PASS** | `test_phase1_to_phase2_migration_preserves_rows_and_is_idempotent` verified Phase 1 rows survive and repeated `init_db()` is safe. |
| **9. Storage Cleanup Verification** | **PASS** | Verified mission delete cleanup, missing-dir delete, and upload-failure cleanup without touching other missions. |
| **10. Telemetry Upload-Order Verification** | **PASS** | Verified both Workflow A (telemetry first) and Workflow B (frames first) + idempotency. |
| **11. Unsorted Timestamp Verification** | **PASS** | Verified reverse-ordered, shuffled, mixed `Z`/offset, duplicate, and invalid ISO-8601 timestamps. |
| **12. Upload Size & Concurrency Verification** | **PASS** | Verified `<`, `==`, and `>` `max_upload_size_bytes` (`413` + `.tmp` cleanup) and concurrent same-media extraction (`[200, 409]`). |
| **App Import, `/health` & `/docs`** | **PASS** | `app.main:app` imported; `GET /api/v1/health` returned `200`; `GET /docs` returned `200` (`SwaggerUIBundle` present). |

---

## 13. Dependency Changes & `pip check` Output

- **Dependency Changes:** None (`requirements.txt` unchanged).
- **`pip check` Output (Recorded Honestly):**
  `backend\.venv\Scripts\python.exe -m pip check` exited with code `1` reporting platform-tag mismatches from Phase 1 wheels (`cp314` wheels installed when venv was initially created, now running under Python `3.12.5`):
  - `greenlet 3.5.6 is not supported on this platform`
  - `httptools 0.9.0 is not supported on this platform`
  - `PyYAML 6.0.4 is not supported on this platform`
  - `SQLAlchemy 2.0.58 is not supported on this platform`
  - `websockets 17.4 is not supported on this platform`

---

## 14. FFmpeg Status

- **Status: NOT VERIFIED** — FFmpeg is not installed on Windows `PATH` (`ffmpeg_available: false` in `/api/v1/health`).
- `503 Service Unavailable` when `extractor="ffmpeg"` is requested remains preserved and verified via `test_missing_ffmpeg_error_handled_clearly`.

---

## 15. Remaining Limitations

1. **Venv Wheel Platform Mismatch:** Recreating `backend/.venv` cleanly under Python `3.12.5` is recommended so `pip check` passes cleanly and Windows process teardown (`-1073741816`) is eliminated.
2. **Process-Local Extraction Lock:** `_MEDIA_LOCKS` guards concurrent requests within a single Uvicorn worker process only; multi-worker deployments would need a file or DB lock.
3. **FFmpeg Binary:** Real FFmpeg subprocess extraction remains untested until FFmpeg is installed on Windows `PATH`.

---

## 16. Final Readiness Verdict

**PASS (Code & Functional Integrity) / PARTIAL (Environment `pip check` & FFmpeg binary)** — All P1–P5 audit findings are fixed and verified by 49 passing tests. Ready to proceed to **Phase 3** once you recreate the clean Python `3.12.5` venv if desired.
