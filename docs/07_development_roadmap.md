# 07. Development Roadmap — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design  
**Structure:** Modular, sequential-with-parallel-tracks phases tailored for a B.Tech final-year engineering team.

---

## Roadmap Overview

```mermaid
flowchart LR
    P0["Phase 0: Requirements & Design (Current)"] --> P1["Phase 1: Backend Core & DB"]
    P1 --> P2["Phase 2: Media & Telemetry Service"]
    P2 --> P3A["Phase 3A: Pipeline A (Human Detection)"]
    P2 --> P3B["Phase 3B: Pipeline B (Damage Detection)"]
    P3A --> P4["Phase 4: Frontend Dashboard & Map"]
    P3B --> P4
    P4 --> P5["Phase 5: Integration, Testing & Reporting"]
```

---

## Phase 1: Backend Foundation, Database & Health API
- **Objectives:** Establish the FastAPI project structure, SQLite/SQLAlchemy persistence layer, Pydantic schemas, and hardware-aware `/health` endpoint.
- **Tasks:**
  1. Initialize Python 3.12 virtual environment and minimal core dependencies (`fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pytest`).
  2. Implement SQLAlchemy models for all 7 tables (`missions`, `uploaded_media`, `processing_jobs`, `detection_locations`, `human_detections`, `damage_detections`, `reports`) with `PRAGMA foreign_keys=ON`.
  3. Implement Mission CRUD endpoints (`POST`, `GET`, `DELETE`) and `/api/v1/health`.
- **Expected Outputs:** Running FastAPI server with Swagger UI (`/docs`), SQLite schema creation, and passing Mission CRUD tests.
- **Dependencies:** Phase 0 approval.
- **Testing Criteria:** Pytest suite verifying mission creation, retrieval, cascade deletion, and health payload.
- **Completion Checklist:**
  - [ ] Virtual environment active on Python 3.12.5
  - [ ] All 7 tables created cleanly in SQLite
  - [ ] `/api/v1/health` accurately reports CPU/CUDA status
  - [ ] All Phase 1 Pytest tests pass

---

## Phase 2: Media Ingestion, FFmpeg Frame Extraction & Telemetry Parser
- **Objectives:** Handle drone image/video uploads, extract sampled frames safely, and parse EXIF / `.srt` / `.csv` / `.json` GPS telemetry.
- **Tasks:**
  1. Implement `POST /api/v1/missions/{mission_id}/media` with file validation and local storage.
  2. Integrate FFmpeg/OpenCV frame extraction (`POST /api/v1/media/{media_id}/extract-frames`) with configurable `sample_fps` and `max_width`.
  3. Implement EXIF GPS extractor and `.srt`/`.csv` telemetry parser + timestamp interpolation (`GeolocationAssociator`).
- **Expected Outputs:** Sampled JPEG frames saved on disk and `detection_locations` records populated with accurate `precision_level` tags.
- **Dependencies:** Phase 1.
- **Testing Criteria:** Pytest tests with sample `.jpg` (with/without EXIF), short test `.mp4`, and sample `.srt` file verifying `EXACT_FRAME_GPS`, `INTERPOLATED_TELEMETRY`, `MISSION_FALLBACK`, and `UNAVAILABLE`.
- **Completion Checklist:**
  - [ ] FFmpeg verified on Windows PATH
  - [ ] Frame extraction bounded in RAM
  - [ ] Missing GPS never fabricates coordinates

---

## Phase 3A: Pipeline A — Aerial Human Detection & Tracking (Independent)
- **Objectives:** Build and benchmark the standalone `human_detection` module, integrate it with the job orchestrator, and persist `human_detections`.
- **Tasks:**
  1. Create `ai_pipelines/human_detection` with a CPU-first `YOLOv8n`/`YOLO11n` wrapper and optional CUDA verification.
  2. Prepare/fine-tune on aerial person dataset (VisDrone / HERIDAL / SARD) and log empirical validation metrics (`mAP@0.5`, `Precision`, `Recall`).
  3. Add lightweight cross-frame tracking (`track_id` assignment).
  4. Wire `POST /api/v1/media/{media_id}/jobs/human-detection` and `GET /api/v1/missions/{mission_id}/detections/humans`.
- **Expected Outputs:** Independent Pipeline A package, evaluation notebook/report, and working async job execution.
- **Dependencies:** Phase 2.
- **Testing Criteria:** Unit tests with mocked/lightweight detector verifying schema, confidence filtering, and `track_id` persistence; benchmark run on CPU.
- **Completion Checklist:**
  - [ ] Zero imports from Pipeline B
  - [ ] Runs end-to-end on CPU without CUDA
  - [ ] Empirical metrics documented

---

## Phase 3B: Pipeline B — Infrastructure Damage Detection (Independent)
- **Objectives:** Build and train/evaluate the standalone `damage_detection` module on a labeled disaster dataset and integrate it with the job orchestrator.
- **Tasks:**
  1. Create `ai_pipelines/damage_detection` with explicit `severity_supported` flag.
  2. Curate/convert drone damage dataset (RescueNet / FloodNet / ISBDA, with optional xBD comparison) and train lightweight model within 6 GB VRAM (or Colab + local `.pt` export).
  3. Document confusion matrix, `Macro-F1`, and satellite-to-drone findings.
  4. Wire `POST /api/v1/media/{media_id}/jobs/damage-detection` and `GET /api/v1/missions/{mission_id}/detections/damage`.
- **Expected Outputs:** Independent Pipeline B package, trained weights, evaluation metrics, and working async job execution.
- **Dependencies:** Phase 2 (can run in parallel with Phase 3A).
- **Testing Criteria:** Unit tests verifying `severity_supported` honesty flag, bounding box persistence, and independent job execution.
- **Completion Checklist:**
  - [ ] Zero imports from Pipeline A
  - [ ] Damage severity only emitted when backed by trained model
  - [ ] Empirical `Macro-F1` and confusion matrix documented

---

## Phase 4: Frontend Dashboard, Overlay Viewer, Recharts & Leaflet Map
- **Objectives:** Build the React + Vite + TypeScript + Tailwind CSS user interface for mission management, detection review, analytics, and mapping.
- **Tasks:**
  1. Scaffold Vite + React + TS + Tailwind CSS + Recharts + Leaflet project.
  2. Build Mission List & Detail views, Media Uploader, and Job Status Poller.
  3. Build Frame Inspector with HTML5 Canvas / SVG bounding box overlays and Pipeline A/B layer toggles + operator verification (`confirmed` / `false_positive`).
  4. Build Analytics tab (Recharts) and Geospatial Map tab (Leaflet + OpenStreetMap) with precision badges and unmapped-detections banner.
- **Expected Outputs:** Complete interactive SPA communicating with FastAPI backend.
- **Dependencies:** Phase 1–3B API contracts.
- **Testing Criteria:** Vitest + React Testing Library unit/component tests for mission list, detection filters, verification actions, and map fallback banners.
- **Completion Checklist:**
  - [ ] TypeScript compiles with zero errors
  - [ ] Vitest component tests pass
  - [ ] Map clearly distinguishes `EXACT_FRAME_GPS` vs `MISSION_FALLBACK`

---

## Phase 5: Reporting, End-to-End Verification & Final Documentation
- **Objectives:** Implement mission report generation, run full-stack integration tests, verify optional GPU mode independently, and finalize academic project documentation.
- **Tasks:**
  1. Implement `POST/GET` report endpoints (JSON & Markdown export).
  2. Run full-stack E2E verification on sample disaster media (CPU mode and, if CUDA installed, GPU mode).
  3. Finalize B.Tech project report, demo script, and architecture diagrams.
- **Expected Outputs:** Tested, demo-ready AeroResQ prototype with verified CPU and optional GPU benchmarks.
- **Dependencies:** Phase 4.
- **Testing Criteria:** Full Pytest + Vitest suite passing; manual E2E walkthrough checklist completed.
- **Completion Checklist:**
  - [ ] Report export includes verification counts and geolocation caveats
  - [ ] All automated tests pass
  - [ ] Demo media and walkthrough verified
