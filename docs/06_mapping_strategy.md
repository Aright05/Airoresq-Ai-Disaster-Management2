# 06. Mapping & Geolocation Strategy — AeroResQ

**Phase:** Phase 0 — Requirement Analysis and System Design  
**Map Stack:** Leaflet + OpenStreetMap (Frontend), Python Telemetry Parser (Backend)

---

## 1. Core Principle: Geospatial Honesty

In disaster response, **a fabricated or falsely precise coordinate is worse than no coordinate at all**—it can misdirect rescue teams to the wrong building. AeroResQ enforces a strict **four-tier precision model** so the UI, API, and reports always communicate exactly how a coordinate was obtained:

| Precision Level | Meaning | Displayed on Map? |
| :--- | :--- | :--- |
| `EXACT_FRAME_GPS` | Coordinates extracted directly from the image EXIF or an exact-timestamp telemetry entry. | Yes (Standard marker + exact GPS badge) |
| `INTERPOLATED_TELEMETRY` | Video frame timestamp lies between two telemetry log entries; position linearly interpolated. | Yes (Marker + interpolated badge) |
| `MISSION_FALLBACK` | Media has no GPS, but the operator provided `base_latitude` / `base_longitude` for the mission. | Yes (Area/cluster marker with warning label: *"Mission-level fallback; not frame-specific"*) |
| `UNAVAILABLE` | Neither media telemetry nor mission coordinates exist (`latitude = null`, `longitude = null`). | **No** (Excluded from map; shown in "Unmapped Detections" list) |

---

## 2. Important Technical Distinction: Drone Position vs. Target Ground Position

Most consumer and commercial drone footage embeds the **aircraft's GPS position** (where the drone was flying), not the exact ground coordinate of a detected pixel inside the frame.
- Computing true pixel-to-ground coordinates requires **camera intrinsic parameters (FOV, focal length)**, **gimbal orientation (pitch, yaw, roll)**, **altitude Above Ground Level (AGL)**, and a **Digital Elevation Model (DEM)**.
- Because many uploaded videos lack full gimbal/DEM metadata, AeroResQ maps detections to the **drone's recorded GPS position at that frame** (with an explicit UI note that coordinates represent the *capture location / approximate area*, not surveyed ground truth).

---

## 3. Telemetry Sources & Ingestion

### 3.1 Static Drone Images (`.jpg`, `.png`)
- Parsed using `Pillow` / `exifread` (or `piexif`).
- Extracts `GPSInfo` tags (`GPSLatitude`, `GPSLatitudeRef`, `GPSLongitude`, `GPSLongitudeRef`, `GPSAltitude`) and converts DMS (Degrees, Minutes, Seconds) to signed decimal degrees.
- If valid EXIF GPS is present → `precision_level = EXACT_FRAME_GPS`, `source_type = exif`.

### 3.2 Drone Video + Sidecar Telemetry (`.srt`, `.csv`, `.json`)
Consumer drones (e.g., DJI) commonly record a companion `.srt` subtitle file containing per-second or per-frame telemetry:
```text
1
00:00:00,000 --> 00:00:01,000
GPS (78.0000, 12.0000, 45.2M), D 120m, H 45m ...
```
*(Note: numbers above are format illustration only.)*

AeroResQ will support:
1. **`.srt` Parser:** Regex-based extraction of start/end timestamps (`HH:MM:SS,mmm`) and latitude/longitude/altitude fields.
2. **`.csv` / `.json` Flight Log Parser:** Standardized column/key mapping (`timestamp_seconds` or ISO `timestamp`, `latitude`, `longitude`, `altitude_meters`).

---

## 4. Timestamp Synchronization Algorithm

When a video is sampled at `sample_fps` (e.g., 1.0 FPS), each extracted frame $i$ has a media timestamp:
$$t_i = \frac{i}{\text{sample\_fps}}$$

To associate $t_i$ with the telemetry log:
1. **Exact Match:** If a telemetry entry exists within $\pm 0.25\text{ s}$ of $t_i$, assign its coordinates directly (`EXACT_FRAME_GPS`).
2. **Linear Interpolation:** If telemetry entries exist at $t_a < t_i < t_b$ with $(t_b - t_a) \le 5.0\text{ s}$, compute:
   $$\alpha = \frac{t_i - t_a}{t_b - t_a}, \quad \text{lat}_i = \text{lat}_a + \alpha(\text{lat}_b - \text{lat}_a), \quad \text{lon}_i = \text{lon}_a + \alpha(\text{lon}_b - \text{lon}_a)$$
   and tag as `INTERPOLATED_TELEMETRY`.
3. **Gap Too Large / No Telemetry:** If $(t_b - t_a) > 5.0\text{ s}$ or no telemetry file was provided:
   - Check if the parent `Mission` has `base_latitude` and `base_longitude`. If yes, assign `MISSION_FALLBACK`.
   - Otherwise, assign `UNAVAILABLE` (`latitude = None`, `longitude = None`).

---

## 5. Frontend Map Visualization (Leaflet + OpenStreetMap)

- **Base Layer:** OpenStreetMap tile layer (`https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`) with proper attribution.
- **Layer Toggles:** Separate Leaflet `LayerGroup`s for **Human Detections (Pipeline A)** and **Damage Detections (Pipeline B)**.
- **Visual Distinction:**
  - Confirmed survivors vs. unreviewed candidates use distinct marker colors/icons.
  - `MISSION_FALLBACK` markers render as a translucent **radius circle** (e.g., 150 m visual indicator) rather than a pinpoint marker, so operators immediately see it is an approximate zone.
- **Unmapped Panel:** If `metadata.unmapped_count > 0` from `GET /api/v1/missions/{mission_id}/map`, the UI displays a clear banner: *"X detections have no GPS metadata and are excluded from the map. View them in the Frame Inspector."*
