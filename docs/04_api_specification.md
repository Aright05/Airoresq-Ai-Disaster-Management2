# 04. REST API Specification — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design  
**Base URL:** `/api/v1`  
**Serialization:** JSON (`application/json`) and `multipart/form-data` for file uploads.  
**Validation:** All request and response schemas are enforced via Pydantic v2.

> **Note on Example Payloads:** All IDs, timestamps, file sizes, confidence values, and coordinates in this document are **synthetic schema examples** for API contract illustration only—not real model predictions or real GPS measurements.

---

## 1. Endpoint Summary

| Domain | Method | Path | Purpose |
| :--- | :--- | :--- | :--- |
| **Health** | `GET` | `/api/v1/health` | Check API status, Python/PyTorch versions, and CPU/CUDA availability. |
| **Missions** | `POST` | `/api/v1/missions` | Create a new disaster mission. |
| **Missions** | `GET` | `/api/v1/missions` | List all missions. |
| **Missions** | `GET` | `/api/v1/missions/{mission_id}` | Get mission details and summary counts. |
| **Missions** | `DELETE` | `/api/v1/missions/{mission_id}` | Delete a mission and its associated data. |
| **Media** | `POST` | `/api/v1/missions/{mission_id}/media` | Upload drone image/video and optional telemetry sidecar. |
| **Media** | `GET` | `/api/v1/missions/{mission_id}/media` | List media items for a mission. |
| **Video Processing** | `POST` | `/api/v1/media/{media_id}/extract-frames` | Extract/re-sample video frames at a configured FPS. |
| **Video Processing** | `GET` | `/api/v1/media/{media_id}/frames/{frame_index}` | Retrieve a specific sampled frame image (JPEG). |
| **AI Pipelines** | `POST` | `/api/v1/media/{media_id}/jobs/human-detection` | Queue Pipeline A (Human Detection) job. |
| **AI Pipelines** | `POST` | `/api/v1/media/{media_id}/jobs/damage-detection` | Queue Pipeline B (Infrastructure Damage Detection) job. |
| **Jobs** | `GET` | `/api/v1/jobs/{job_id}` | Poll job status, progress, and errors. |
| **Detections** | `GET` | `/api/v1/missions/{mission_id}/detections/humans` | Retrieve human detections (with filters). |
| **Detections** | `GET` | `/api/v1/missions/{mission_id}/detections/damage` | Retrieve damage detections (with filters). |
| **Detections** | `PATCH` | `/api/v1/detections/humans/{detection_id}` | Update operator verification status/notes for a human detection. |
| **Detections** | `PATCH` | `/api/v1/detections/damage/{detection_id}` | Update operator verification status/notes for a damage detection. |
| **Mapping** | `GET` | `/api/v1/missions/{mission_id}/map` | Retrieve GeoJSON FeatureCollection of geolocated detections + precision metadata. |
| **Reports** | `POST` | `/api/v1/missions/{mission_id}/reports` | Generate a new mission summary report. |
| **Reports** | `GET` | `/api/v1/missions/{mission_id}/reports` | List generated reports for a mission. |
| **Reports** | `GET` | `/api/v1/reports/{report_id}` | Retrieve full report payload or downloadable file. |

---

## 2. Detailed Endpoint Specifications

### 2.1 Health Check

#### `GET /api/v1/health`
Reports service readiness and hardware runtime state (CPU vs. optional CUDA).

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "aeroresq-backend",
  "python_version": "3.12.5",
  "pytorch_version": "2.4.0+cpu",
  "cuda_available": false,
  "active_device": "cpu",
  "ffmpeg_available": true
}
```

---

### 2.2 Mission Management

#### `POST /api/v1/missions`
**Request Body:**
```json
{
  "name": "Example Coastal Flood Survey",
  "disaster_type": "flood",
  "description": "Post-storm aerial survey of Sector 4.",
  "base_latitude": null,
  "base_longitude": null,
  "location_label": "Sector 4 (Example)"
}
```
**Response `201 Created`:**
```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "name": "Example Coastal Flood Survey",
  "disaster_type": "flood",
  "description": "Post-storm aerial survey of Sector 4.",
  "base_latitude": null,
  "base_longitude": null,
  "location_label": "Sector 4 (Example)",
  "created_at": "2026-12-04T06:30:00Z",
  "updated_at": "2026-12-04T06:30:00Z"
}
```

#### `GET /api/v1/missions`
Returns a list of missions (`200 OK`).

#### `GET /api/v1/missions/{mission_id}`
Returns mission details plus aggregated media and detection counts (`200 OK`).

#### `DELETE /api/v1/missions/{mission_id}`
Deletes the mission and cascades to media, jobs, detections, and reports (`204 No Content`).

---

### 2.3 Media Upload & Video Processing

#### `POST /api/v1/missions/{mission_id}/media`
Accepts `multipart/form-data` with:
- `file`: Drone image (`.jpg`, `.png`) or video (`.mp4`, `.mov`, `.avi`)
- `telemetry_file` (optional): Sidecar log (`.srt`, `.csv`, `.json`)

**Response `201 Created`:**
```json
{
  "id": "22222222-2222-4222-8222-222222222222",
  "mission_id": "11111111-1111-4111-8111-111111111111",
  "filename": "survey_clip_01.mp4",
  "media_type": "video",
  "file_size_bytes": 15482910,
  "width": 1920,
  "height": 1080,
  "duration_seconds": 30.0,
  "fps": 30.0,
  "sampled_frame_count": 0,
  "has_embedded_gps": false,
  "uploaded_at": "2026-12-04T06:32:00Z"
}
```

#### `POST /api/v1/media/{media_id}/extract-frames`
Extracts sampled frames from an uploaded video using FFmpeg/OpenCV.

**Request Body:**
```json
{
  "sample_fps": 1.0,
  "max_width": 1280
}
```
**Response `200 OK`:**
```json
{
  "media_id": "22222222-2222-4222-8222-222222222222",
  "sample_fps": 1.0,
  "sampled_frame_count": 30,
  "status": "frames_ready"
}
```

#### `GET /api/v1/media/{media_id}/frames/{frame_index}`
Returns the raw JPEG image for the requested sampled frame (`200 OK`, `image/jpeg`).

---

### 2.4 Independent AI Pipeline Jobs

#### `POST /api/v1/media/{media_id}/jobs/human-detection`
Queues **Pipeline A** independently.

**Request Body:**
```json
{
  "confidence_threshold": 0.35,
  "enable_tracking": true,
  "sample_fps": 1.0,
  "device": "cpu"
}
```
**Response `202 Accepted`:**
```json
{
  "id": "33333333-3333-4333-8333-333333333333",
  "mission_id": "11111111-1111-4111-8111-111111111111",
  "media_id": "22222222-2222-4222-8222-222222222222",
  "pipeline_type": "human_detection",
  "status": "queued",
  "progress_percent": 0.0,
  "model_name": "yolov8n-aerial-human",
  "device_used": "cpu",
  "created_at": "2026-12-04T06:35:00Z"
}
```

#### `POST /api/v1/media/{media_id}/jobs/damage-detection`
Queues **Pipeline B** independently.

**Request Body:**
```json
{
  "confidence_threshold": 0.40,
  "sample_fps": 1.0,
  "device": "cpu"
}
```
**Response `202 Accepted`:**
```json
{
  "id": "44444444-4444-4444-8444-444444444444",
  "mission_id": "11111111-1111-4111-8111-111111111111",
  "media_id": "22222222-2222-4222-8222-222222222222",
  "pipeline_type": "damage_detection",
  "status": "queued",
  "progress_percent": 0.0,
  "model_name": "yolov8n-damage-classifier",
  "device_used": "cpu",
  "created_at": "2026-12-04T06:35:10Z"
}
```

#### `GET /api/v1/jobs/{job_id}`
**Response `200 OK`:**
```json
{
  "id": "33333333-3333-4333-8333-333333333333",
  "pipeline_type": "human_detection",
  "status": "completed",
  "progress_percent": 100.0,
  "device_used": "cpu",
  "error_message": null,
  "started_at": "2026-12-04T06:35:02Z",
  "completed_at": "2026-12-04T06:35:45Z"
}
```

---

### 2.5 Detection Retrieval & Verification

#### `GET /api/v1/missions/{mission_id}/detections/humans?min_confidence=0.3&verification_status=unreviewed`
**Response `200 OK`:**
```json
{
  "mission_id": "11111111-1111-4111-8111-111111111111",
  "count": 1,
  "items": [
    {
      "id": "55555555-5555-4555-8555-555555555555",
      "media_id": "22222222-2222-4222-8222-222222222222",
      "frame_index": 4,
      "timestamp_seconds": 4.0,
      "track_id": "person_track_01",
      "bbox": [412.0, 220.0, 448.0, 275.0],
      "confidence": 0.78,
      "verification_status": "unreviewed",
      "location": {
        "latitude": null,
        "longitude": null,
        "precision_level": "UNAVAILABLE",
        "source_type": "none"
      }
    }
  ]
}
```

#### `GET /api/v1/missions/{mission_id}/detections/damage`
**Response `200 OK`:**
```json
{
  "mission_id": "11111111-1111-4111-8111-111111111111",
  "count": 1,
  "items": [
    {
      "id": "66666666-6666-4666-8666-666666666666",
      "media_id": "22222222-2222-4222-8222-222222222222",
      "frame_index": 4,
      "timestamp_seconds": 4.0,
      "structure_label": "building",
      "damage_severity": "major_damage",
      "severity_supported": true,
      "bbox": [100.0, 150.0, 380.0, 420.0],
      "confidence": 0.81,
      "verification_status": "unreviewed",
      "location": {
        "latitude": null,
        "longitude": null,
        "precision_level": "UNAVAILABLE",
        "source_type": "none"
      }
    }
  ]
}
```

#### `PATCH /api/v1/detections/humans/{detection_id}` (and `/detections/damage/{detection_id}`)
**Request Body:**
```json
{
  "verification_status": "confirmed",
  "operator_notes": "Confirmed person waving on rooftop."
}
```
**Response `200 OK`:** Returns the updated detection object.

---

### 2.6 Mapping (GeoJSON)

#### `GET /api/v1/missions/{mission_id}/map`
Returns only detections that have valid coordinates (`EXACT_FRAME_GPS`, `INTERPOLATED_TELEMETRY`, or `MISSION_FALLBACK`), plus a count of unmapped detections (`UNAVAILABLE`) so the UI never silently hides unmapped findings.

**Response `200 OK`:**
```json
{
  "type": "FeatureCollection",
  "metadata": {
    "mission_id": "11111111-1111-4111-8111-111111111111",
    "mapped_count": 1,
    "unmapped_count": 1
  },
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [0.0, 0.0]
      },
      "properties": {
        "detection_id": "55555555-5555-4555-8555-555555555555",
        "category": "human_detection",
        "confidence": 0.78,
        "verification_status": "confirmed",
        "precision_level": "EXACT_FRAME_GPS",
        "note": "Placeholder coordinates [0.0, 0.0] for schema illustration only."
      }
    }
  ]
}
```

---

### 2.7 Reports

#### `POST /api/v1/missions/{mission_id}/reports`
**Request Body:**
```json
{
  "title": "Sector 4 Initial Assessment",
  "format": "json"
}
```
**Response `201 Created`:**
```json
{
  "id": "77777777-7777-4777-8777-777777777777",
  "mission_id": "11111111-1111-4111-8111-111111111111",
  "title": "Sector 4 Initial Assessment",
  "format": "json",
  "total_human_candidates": 12,
  "confirmed_survivors": 3,
  "total_damage_detections": 8,
  "created_at": "2026-12-04T07:00:00Z"
}
```

#### `GET /api/v1/missions/{mission_id}/reports` & `GET /api/v1/reports/{report_id}`
Lists reports or returns the full structured JSON / Markdown report content (`200 OK`).
