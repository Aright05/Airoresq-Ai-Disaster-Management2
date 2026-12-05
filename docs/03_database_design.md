# 03. Database Design — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design  
**Database Engine:** SQLite (Initial) via SQLAlchemy 2.x ORM  
**Migration Path:** Schema uses standard ANSI-compatible types (`String`, `Integer`, `Float`, `DateTime`, `Text`, `Boolean`) so it can migrate to PostgreSQL in future work if needed.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    MISSIONS ||--o{ UPLOADED_MEDIA : "contains"
    MISSIONS ||--o{ PROCESSING_JOBS : "schedules"
    MISSIONS ||--o{ REPORTS : "generates"

    UPLOADED_MEDIA ||--o{ PROCESSING_JOBS : "processed_by"
    PROCESSING_JOBS ||--o{ HUMAN_DETECTIONS : "produces"
    PROCESSING_JOBS ||--o{ DAMAGE_DETECTIONS : "produces"

    UPLOADED_MEDIA ||--o{ HUMAN_DETECTIONS : "source_of"
    UPLOADED_MEDIA ||--o{ DAMAGE_DETECTIONS : "source_of"

    DETECTION_LOCATIONS ||--o| HUMAN_DETECTIONS : "locates"
    DETECTION_LOCATIONS ||--o| DAMAGE_DETECTIONS : "locates"

    MISSIONS {
        string id PK
        string name
        string disaster_type
        text description
        float base_latitude
        float base_longitude
        string location_label
        datetime created_at
        datetime updated_at
    }

    UPLOADED_MEDIA {
        string id PK
        string mission_id FK
        string filename
        string media_type
        string file_path
        string telemetry_path
        integer file_size_bytes
        integer width
        integer height
        float duration_seconds
        float fps
        integer sampled_frame_count
        boolean has_embedded_gps
        datetime uploaded_at
    }

    PROCESSING_JOBS {
        string id PK
        string mission_id FK
        string media_id FK
        string pipeline_type
        string status
        float progress_percent
        string model_name
        string device_used
        float confidence_threshold
        float sample_fps
        text error_message
        datetime created_at
        datetime started_at
        datetime completed_at
    }

    HUMAN_DETECTIONS {
        string id PK
        string job_id FK
        string media_id FK
        string location_id FK
        integer frame_index
        float timestamp_seconds
        string track_id
        float bbox_x1
        float bbox_y1
        float bbox_x2
        float bbox_y2
        float confidence
        string verification_status
        text operator_notes
        datetime created_at
    }

    DAMAGE_DETECTIONS {
        string id PK
        string job_id FK
        string media_id FK
        string location_id FK
        integer frame_index
        float timestamp_seconds
        string structure_label
        string damage_severity
        boolean severity_supported
        float bbox_x1
        float bbox_y1
        float bbox_x2
        float bbox_y2
        float confidence
        string verification_status
        text operator_notes
        datetime created_at
    }

    DETECTION_LOCATIONS {
        string id PK
        string media_id FK
        integer frame_index
        float latitude
        float longitude
        float altitude_meters
        string precision_level
        string source_type
        datetime recorded_at
    }

    REPORTS {
        string id PK
        string mission_id FK
        string title
        string format
        integer total_human_candidates
        integer confirmed_survivors
        integer total_damage_detections
        text summary_json
        string file_path
        datetime created_at
    }
```

---

## 2. Table Specifications

### 2.1 `missions`
Stores top-level disaster response missions.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `name` | `VARCHAR(150)` | `NOT NULL` | Human-readable mission title (e.g., "Sector 4 Flood Survey"). |
| `disaster_type` | `VARCHAR(50)` | `NOT NULL` | Enum-like string: `earthquake`, `flood`, `landslide`, `fire`, `cyclone`, `other`. |
| `description` | `TEXT` | `NULL` | Optional operational notes. |
| `base_latitude` | `FLOAT` | `NULL` | Optional mission center latitude (used only as `MISSION_FALLBACK` if media lacks GPS). |
| `base_longitude` | `FLOAT` | `NULL` | Optional mission center longitude. |
| `location_label` | `VARCHAR(200)` | `NULL` | Human-readable area name. |
| `created_at` | `DATETIME` | `NOT NULL` | UTC creation timestamp. |
| `updated_at` | `DATETIME` | `NOT NULL` | UTC last-updated timestamp. |

### 2.2 `uploaded_media`
Stores metadata for uploaded drone images, videos, and optional telemetry sidecars.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `mission_id` | `VARCHAR(36)` | `FOREIGN KEY -> missions.id (ON DELETE CASCADE)` | Parent mission. |
| `filename` | `VARCHAR(255)` | `NOT NULL` | Original sanitized filename. |
| `media_type` | `VARCHAR(20)` | `NOT NULL` | `image` or `video`. |
| `file_path` | `VARCHAR(500)` | `NOT NULL` | Relative path inside local storage directory. |
| `telemetry_path` | `VARCHAR(500)` | `NULL` | Relative path to optional `.srt`, `.csv`, or `.json` sidecar file. |
| `file_size_bytes` | `INTEGER` | `NOT NULL` | File size in bytes. |
| `width` | `INTEGER` | `NULL` | Frame/image width in pixels. |
| `height` | `INTEGER` | `NULL` | Frame/image height in pixels. |
| `duration_seconds` | `FLOAT` | `NULL` | Video duration (`NULL` for static images). |
| `fps` | `FLOAT` | `NULL` | Native video FPS (`NULL` for static images). |
| `sampled_frame_count` | `INTEGER` | `NOT NULL, DEFAULT 0` | Number of frames extracted for analysis (1 for images). |
| `has_embedded_gps` | `BOOLEAN` | `NOT NULL, DEFAULT FALSE` | Whether EXIF or telemetry GPS was found. |
| `uploaded_at` | `DATETIME` | `NOT NULL` | UTC upload timestamp. |

### 2.3 `processing_jobs`
Tracks independent executions of Pipeline A and Pipeline B.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `mission_id` | `VARCHAR(36)` | `FOREIGN KEY -> missions.id (ON DELETE CASCADE)` | Parent mission. |
| `media_id` | `VARCHAR(36)` | `FOREIGN KEY -> uploaded_media.id (ON DELETE CASCADE)` | Target media item. |
| `pipeline_type` | `VARCHAR(30)` | `NOT NULL` | `human_detection` (Pipeline A) or `damage_detection` (Pipeline B). |
| `status` | `VARCHAR(20)` | `NOT NULL` | `queued`, `running`, `completed`, or `failed`. |
| `progress_percent` | `FLOAT` | `NOT NULL, DEFAULT 0.0` | Completion percentage (`0.0` to `100.0`). |
| `model_name` | `VARCHAR(100)` | `NOT NULL` | Identifier of model weights used (e.g., `yolov8n-visdrone`). |
| `device_used` | `VARCHAR(20)` | `NOT NULL` | `cpu` or `cuda:0`. |
| `confidence_threshold` | `FLOAT` | `NOT NULL` | Minimum confidence threshold applied. |
| `sample_fps` | `FLOAT` | `NULL` | Sampling rate used for video frames. |
| `error_message` | `TEXT` | `NULL` | Failure reason if `status == 'failed'`. |
| `created_at` | `DATETIME` | `NOT NULL` | Job submission time. |
| `started_at` | `DATETIME` | `NULL` | Execution start time. |
| `completed_at` | `DATETIME` | `NULL` | Execution end time. |

### 2.4 `detection_locations`
Stores geolocation metadata associated with a specific media item or frame. Kept in a separate normalized table so multiple detections in the same frame share one location record and precision metadata is explicit.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `media_id` | `VARCHAR(36)` | `FOREIGN KEY -> uploaded_media.id (ON DELETE CASCADE)` | Source media. |
| `frame_index` | `INTEGER` | `NOT NULL` | `0` for static images; sampled frame index for videos. |
| `latitude` | `FLOAT` | `NULL` | Decimal degrees (`NULL` if `precision_level == 'UNAVAILABLE'`). |
| `longitude` | `FLOAT` | `NULL` | Decimal degrees (`NULL` if `precision_level == 'UNAVAILABLE'`). |
| `altitude_meters` | `FLOAT` | `NULL` | Relative or MSL altitude if available in telemetry. |
| `precision_level` | `VARCHAR(30)` | `NOT NULL` | `EXACT_FRAME_GPS`, `INTERPOLATED_TELEMETRY`, `MISSION_FALLBACK`, or `UNAVAILABLE`. |
| `source_type` | `VARCHAR(30)` | `NOT NULL` | `exif`, `srt_log`, `csv_log`, `mission_base`, or `none`. |
| `recorded_at` | `DATETIME` | `NULL` | Telemetry timestamp if available. |

### 2.5 `human_detections`
Stores candidate human survivor detections produced by Pipeline A.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `job_id` | `VARCHAR(36)` | `FOREIGN KEY -> processing_jobs.id (ON DELETE CASCADE)` | Producing Pipeline A job. |
| `media_id` | `VARCHAR(36)` | `FOREIGN KEY -> uploaded_media.id (ON DELETE CASCADE)` | Source media. |
| `location_id` | `VARCHAR(36)` | `FOREIGN KEY -> detection_locations.id (ON DELETE SET NULL)` | Optional linked geolocation record. |
| `frame_index` | `INTEGER` | `NOT NULL` | Frame index in media. |
| `timestamp_seconds` | `FLOAT` | `NOT NULL, DEFAULT 0.0` | Video timestamp in seconds. |
| `track_id` | `VARCHAR(50)` | `NULL` | Cross-frame tracker ID (e.g., `person_track_04`). |
| `bbox_x1` | `FLOAT` | `NOT NULL` | Normalized or pixel X1 coordinate (consistent pixel space). |
| `bbox_y1` | `FLOAT` | `NOT NULL` | Pixel Y1 coordinate. |
| `bbox_x2` | `FLOAT` | `NOT NULL` | Pixel X2 coordinate. |
| `bbox_y2` | `FLOAT` | `NOT NULL` | Pixel Y2 coordinate. |
| `confidence` | `FLOAT` | `NOT NULL` | Detection confidence (`0.0` to `1.0`). |
| `verification_status` | `VARCHAR(20)` | `NOT NULL, DEFAULT 'unreviewed'` | `unreviewed`, `confirmed`, or `false_positive`. |
| `operator_notes` | `TEXT` | `NULL` | Human analyst notes. |
| `created_at` | `DATETIME` | `NOT NULL` | Creation timestamp. |

### 2.6 `damage_detections`
Stores infrastructure and structural damage detections produced by Pipeline B.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `job_id` | `VARCHAR(36)` | `FOREIGN KEY -> processing_jobs.id (ON DELETE CASCADE)` | Producing Pipeline B job. |
| `media_id` | `VARCHAR(36)` | `FOREIGN KEY -> uploaded_media.id (ON DELETE CASCADE)` | Source media. |
| `location_id` | `VARCHAR(36)` | `FOREIGN KEY -> detection_locations.id (ON DELETE SET NULL)` | Optional linked geolocation record. |
| `frame_index` | `INTEGER` | `NOT NULL` | Frame index in media. |
| `timestamp_seconds` | `FLOAT` | `NOT NULL, DEFAULT 0.0` | Video timestamp in seconds. |
| `structure_label` | `VARCHAR(50)` | `NOT NULL` | e.g., `building`, `road`, `bridge`. |
| `damage_severity` | `VARCHAR(30)` | `NOT NULL` | `no_damage`, `minor_damage`, `major_damage`, `destroyed`, or `unclassified`. |
| `severity_supported` | `BOOLEAN` | `NOT NULL` | `TRUE` only if model was trained for damage severity; `FALSE` if `unclassified`. |
| `bbox_x1` | `FLOAT` | `NOT NULL` | Pixel X1 coordinate. |
| `bbox_y1` | `FLOAT` | `NOT NULL` | Pixel Y1 coordinate. |
| `bbox_x2` | `FLOAT` | `NOT NULL` | Pixel X2 coordinate. |
| `bbox_y2` | `FLOAT` | `NOT NULL` | Pixel Y2 coordinate. |
| `confidence` | `FLOAT` | `NOT NULL` | Detection confidence (`0.0` to `1.0`). |
| `verification_status` | `VARCHAR(20)` | `NOT NULL, DEFAULT 'unreviewed'` | `unreviewed`, `confirmed`, or `false_positive`. |
| `operator_notes` | `TEXT` | `NULL` | Human analyst notes. |
| `created_at` | `DATETIME` | `NOT NULL` | Creation timestamp. |

### 2.7 `reports`
Stores generated mission summary reports.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | UUIDv4 string identifier. |
| `mission_id` | `VARCHAR(36)` | `FOREIGN KEY -> missions.id (ON DELETE CASCADE)` | Parent mission. |
| `title` | `VARCHAR(200)` | `NOT NULL` | Report title. |
| `format` | `VARCHAR(20)` | `NOT NULL` | `json` or `markdown`. |
| `total_human_candidates` | `INTEGER` | `NOT NULL` | Total Pipeline A detections included. |
| `confirmed_survivors` | `INTEGER` | `NOT NULL` | Count of `verification_status == 'confirmed'`. |
| `total_damage_detections` | `INTEGER` | `NOT NULL` | Total Pipeline B detections included. |
| `summary_json` | `TEXT` | `NOT NULL` | Serialized structured summary payload. |
| `file_path` | `VARCHAR(500)` | `NULL` | Path to exported report file if saved on disk. |
| `created_at` | `DATETIME` | `NOT NULL` | Report generation timestamp. |

---

## 3. SQLite Configuration Notes

- Enable foreign key enforcement on every SQLite connection via `PRAGMA foreign_keys=ON;` in SQLAlchemy's `connect` event listener.
- Enable `PRAGMA journal_mode=WAL;` (Write-Ahead Logging) so FastAPI read queries from the React dashboard do not block when a background job writes detection rows.
- Add indexes on `processing_jobs(mission_id, status)`, `human_detections(media_id, frame_index)`, and `damage_detections(media_id, frame_index)` for fast UI filtering.
