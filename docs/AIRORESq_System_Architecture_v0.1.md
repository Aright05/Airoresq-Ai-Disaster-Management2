# AIRORESq — Proposed System Architecture

**Version:** 0.1 (Discussion Draft)  
**Status:** Proposed architecture based on team discussion; **not an implementation claim**.

> **Scope Notice:** This document distinguishes between **Task 1 (Initial Model Prototype)**—which is the team's immediate priority—and **Later System Modules (Future Scope)** that will only be designed and built after the AI Human Detection Engine is validated.

---

## 1. Project Overview

**AIRORESq** is proposed as an AI-assisted, drone-based disaster assessment and emergency-response decision-support system. It is intended to help rescue personnel identify possible human presence in drone imagery, review likely locations, coordinate search tasks, and record rescue progress.

AIRORESq is designed strictly as a **decision-support tool** for trained responders; it assists human judgement and never replaces it.

---

## 2. Problem Statement and Objectives

### Problem Statement
During structural collapses, floods, earthquakes, and large-scale emergencies, ground responders face blocked access, hazardous terrain, and limited visibility across wide or multi-story disaster zones. Aerial drones can survey affected areas rapidly, but manual review of raw video feeds is slow, error-prone, and difficult to coordinate across multiple field teams—especially when internet connectivity is unreliable.

### Core Objectives
1. **Automated Aerial Screening:** Detect visible people in drone images and video frames with bounding boxes and confidence scores to assist responder review.
2. **Temporal Awareness:** Track detections across video frames to estimate observed targets without conflating frame counts with unique individuals.
3. **Spatial Context (Future):** Combine drone telemetry, camera geometry, and building context to estimate real-world survivor locations.
4. **Coordinated Field Response (Future):** Provide shared survivor case records, atomic task claiming, and hazard-aware coordination between command coordinators and field rescuers.
5. **Offline-First Resilience (Future):** Allow field devices to retain cached assignments, log local GPS/status updates, and synchronize safely when connectivity returns.

### Target Users
- **Rescue Coordinator / Command User:** Reviews drone analysis, the shared incident map, survivor cases, rescuer availability, and operational updates.
- **Field Rescuer:** Uses a mobile device to view assigned cases, available location information, routes, and team status, and to submit field verification updates.

---

## 3. Overall System Architecture

The diagram below illustrates the end-to-end proposed architecture, clearly separating the **Phase 1 AI Model Prototype (Task 1)** from **Later System Modules (Future Scope)**.

```mermaid
flowchart TD
    subgraph P1["Phase 1: Footage & AI Model Prototype (Immediate Priority — Task 1)"]
        A2["Manual Image or Video Upload"] --> B["Footage Acquisition"]
        B --> C["Media & Metadata Preparation"]
        C --> D["AI Human Detection (Bounding Boxes & Confidence)"]
        D --> E["Video Tracking & Counting (Track IDs)"]
    end

    subgraph F1["Future Hardware & Spatial Modules"]
        A["Live Drone Camera & Telemetry"] --> B
        E --> F["Detection Events & Human Review"]
        F --> G["Location Estimation & Building/Floor Context"]
        TH["Thermal Imagery Analysis (Future)"] -.-> F
    end

    subgraph F2["Future Coordination & Offline-First Modules"]
        G --> H["Shared Incident & Survivor Case Records"]
        H --> I["Rescue Coordination & Atomic Assignment"]
        H --> K["Command Dashboard"]
        I --> J["Rescuer Mobile Application"]
        J <--> L["Online Synchronization Service"]
        L <--> H
        J --> M["Local Offline Storage"]
        M --> L
    end

    style P1 fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style F1 fill:#fff8e1,stroke:#f57f17,stroke-width:1.5px,stroke-dasharray: 5 5
    style F2 fill:#e3f2fd,stroke:#1565c0,stroke-width:1.5px,stroke-dasharray: 5 5
```

> **Note:** Only the green-shaded **Phase 1** pipeline is targeted for the initial model milestone. All dashed modules are proposed future capabilities and are **not currently implemented**.

---

## 4. Proposed System Modules

### 4.1 Drone Footage Acquisition (Live Footage and Manual Upload)
- **Initial Prototype (Task 1):** Uses manual upload of static drone images and pre-recorded video files.
- **Future Integration:** May ingest supported live video streams and synchronized telemetry directly from compatible drone hardware.
- If a drone recording includes embedded or sidecar metadata, the system must preserve both the original media file and its metadata.
- Live-drone support depends on the selected drone platform, SDK/protocol, camera payload, and hardware compatibility.

### 4.2 Drone Telemetry, Metadata, and Media Preparation
- Validate uploaded media files and preserve originals untouched for auditability.
- Extract video frames with exact frame indices and timestamps.
- Prepare frames (resizing/formatting) for the object-detection model while keeping the source video, frame index, and timestamp linked to every detection record.
- When drone telemetry is available (e.g., GNSS coordinates, altitude, speed, gimbal pitch/yaw), parse and time-synchronize it with the corresponding video frames.

![Drone Flight Telemetry and On-Screen Display Reference](../img/Screenshot%202026-12-03%20001405.png)
*Figure 1: Reference example of a drone flight On-Screen Display (OSD) showing GPS lock, altitude, horizontal/vertical speed, battery, and camera settings—illustrating the type of telemetry metadata that can be time-synchronized with video frames in future phases.*

### 4.3 AI-Based Human Detection
- Detect visible people in drone images and extracted video frames.
- Return bounding-box coordinates (`bbox_xyxy`), class label (`person`), and confidence score for human review.
- **Important Capability Boundary:** The initial model does **not** determine whether a person is injured, unconscious, or alive.
- Isolated body parts, people fully or partially hidden behind debris, and thermal-only signatures require separate research and specialized training data.

![Aerial Human Detection with Bounding Boxes](../img/aerial_human_detection.png)
*Figure 2: Conceptual illustration of AIRORESq aerial human detection output showing bounding boxes, confidence scores, frame index, and per-frame detection count.*

### 4.4 Object Tracking and Counting
- Associate detections across consecutive video frames and assign temporary **Track IDs**.
- Report **per-frame detections** (`current_frame_count`) separately from **estimated unique tracks observed over a clip** (`unique_track_ids_seen`).
- Tracking IDs can fragment or switch when people are occluded or when the drone camera moves rapidly; they are **estimates**, not guaranteed real-world identities.
- Any user-interface reset must reset only the current video/session counters—never training data or model weights.

![Multi-Frame Video Tracking with Persistent Track IDs](../img/video_tracking_ids.png)
*Figure 3: Conceptual illustration of multi-object tracking across consecutive moving-drone frames (`Frame t`, `Frame t+1`, `Frame t+2`), maintaining temporary Track IDs (`ID: 07`, `ID: 12`, `ID: 15`) and separating current-frame count from estimated clip-level track IDs.*

### 4.5 Survivor Location Estimation
Two distinct levels of location must never be confused:
1. **Image Location:** Where an object appears inside the video frame (pixel / bounding-box coordinates).
2. **Estimated Real-World Location:** A geographic (latitude/longitude) or building-relative position.

A drone's GPS coordinate alone does **not** reveal the exact ground position of a person visible in an angled camera frame. Real-world localization requires time-synchronized drone GNSS, altitude, camera/gimbal orientation, camera calibration, terrain/building geometry, and explicit uncertainty estimation.

![Geometric Ray-Casting for Drone-to-Ground Localization](../img/Screenshot%202026-12-03%20001013.png)
*Figure 4: Conceptual geometric projection workflow—mapping an image coordinate `(x, y)` from a drone at pose `(X, Y, Z)` with camera angles `(α, β)` onto an estimated real-world ground position `(X', Y', 0)`.*

### 4.6 Building Mapping and Floor Estimation (Future Module)
In multi-story urban disaster scenarios, knowing only a 2D ground coordinate is insufficient. Future modules aim to project detections onto building footprints or 3D digital twins to estimate floor levels and room/wing proximity.

- Building-floor estimation and precise 3D survivor localization are **advanced research modules** and must be rigorously validated before any operational use.

![3D Building Floor-Plan Mapping Reference](../img/Screenshot%202026-12-03%20000707.png)
*Figure 5: Conceptual reference of a 3D building digital twin / floor-plan interface pinning visual detections to specific interior zones for first responders.*

### 4.7 Thermal Imaging as a Future Capability
Thermal cameras can highlight surface-temperature anomalies in low-light, smoke, or cluttered environments. However:
- **Thermal cameras do not see through solid concrete walls or floors.**
- Thermal signatures must be treated strictly as **possible indicators** and verified by human responders.

![Drone RGB and Thermal Building Inspection Reference](../img/Screenshot%202026-12-03%20000724.png)
*Figure 6: Conceptual reference of dual RGB and thermal drone inspection on a damaged multi-story structure, showing spot temperature readings (`Sp1–Sp4`) alongside GPS coordinates.*

When people are near open windows, doorways, or surface debris, thermal contrast can assist visibility where RGB shadows obscure details:

![Split RGB and Thermal Human Visibility Reference](../img/Screenshot%202026-12-03%20000801.png)
*Figure 7: Conceptual split RGB and thermal comparison illustrating how thermal contrast can highlight human presence in building openings, while remaining limited to line-of-sight surfaces.*

### 4.8 Shared Survivor Case Management (Future Module)
- Assign a unique **Case ID** to each possible survivor detection or search subject.
- Store last observed location, source video, frame timestamp, image evidence, and search history.
- A failed search at one location does **not** automatically mark a detection false or a person rescued; cases remain open for re-check, drone re-scan, or further investigation.
- Close or update a case only after appropriate field verification.
- **Ethical & Accuracy Guideline:** Avoid inferring identity from skin colour. Clothing or accessories may be recorded as descriptive evidence where useful, but matching must be verified by responders.

### 4.9 Rescue Coordination and Assignment (Future Module)
The proposed coordination workflow allows a rescuer to claim an unassigned survivor case based on urgency indicators, accessibility, route conditions, and proximity. Once claimed, the assignment is broadcast to connected devices so other rescuers can focus on other cases.

**Technical Requirements:**
- Use an **atomic server-side claim/lock** so two connected rescuers cannot simultaneously claim the same case.
- Display the assigned rescuer, assignment time, and current status to the team.
- Allow rescuers to report status updates: `arrival`, `unable-to-reach`, `needs-support`, `located`, or `rescued`.
- Route suggestions must consider known hazards and **must not equate the shortest route with the safest route**.

![Command Dashboard Reference for Rescue Coordination](../img/Screenshot%202026-12-03%20001948.png)
*Figure 8: Conceptual reference for the Command Dashboard—displaying responder locations, incident map, active tasks, and team communication.*

![Rescuer Mobile Application Reference](../img/Screenshot%202026-12-03%20002000.png)
*Figure 9: Conceptual reference for the Rescuer Mobile Application—providing hazard reporting, occupant rescue status actions, and field navigation.*

### 4.10 Offline-First Operation and Synchronization (Future Module)
Version 1 should **not** promise live collaboration when all network paths are unavailable.

When a field device loses internet access:
- It retains cached assignments and offline maps where available.
- It records its own GPS readings if local GNSS is available.
- It queues local status updates with timestamps in local storage.
- It displays other rescuers' **last-known locations with last-update timestamps**, never as live positions.
- New assignment claims cannot be guaranteed to reach disconnected devices until connectivity returns.
- Upon reconnection, queued changes synchronize and any conflicts (e.g., dual claims) are flagged for coordinator review.

Phone-to-phone, mesh-radio, and satellite links are future research options, not requirements for the first release.

```mermaid
sequenceDiagram
    participant R as Rescuer Mobile App
    participant L as Local Offline Storage
    participant S as Sync Service & Server

    Note over R,S: Online Operation
    R->>S: Claim Survivor Case (Atomic Lock)
    S-->>R: Lock Confirmed + Cached Map/Cases
    R->>L: Persist Cached State

    Note over R,L: Network Lost (Offline Mode)
    R->>L: Queue Status Update + Local GNSS + Timestamp
    Note right of R: Displays peers' last-known<br/>positions with stale timestamps

    Note over R,S: Connectivity Restored
    L->>S: Upload Queued Updates
    alt No Conflict
        S-->>R: Sync Confirmed
    else Conflict Detected (e.g., Case Already Claimed)
        S-->>R: Flag Conflict for Coordinator Review
    end
```

### 4.11 Survivor Verification and Rescue Records (Future Module)
AIRORESq's operational boundary ends at **rescue completion and handover** to external medical personnel.

```mermaid
stateDiagram-v2
    [*] --> Detected: AI Detection + Human Review
    Detected --> OpenCase: Create Survivor Case ID
    OpenCase --> Assigned: Rescuer Claims Case (Atomic Lock)
    Assigned --> FieldCheck: Rescuer Arrives on Site
    FieldCheck --> OpenCase: Unable to Reach / Needs Re-scan
    FieldCheck --> Located: Survivor Verified in Field
    Located --> RescuedHandover: Rescued & Handed Over to Medical Team
    RescuedHandover --> [*]
```

**Handover Record Fields:**
- Survivor Case ID
- Rescue time and verified location
- Rescuing team / personnel
- Destination or receiving medical facility (if known)
- Handover confirmation and timestamp

> **Boundary:** AIRORESq is **not** a hospital-management application and will not diagnose, prescribe treatment, or manage detailed patient medical records.

---

## 5. First Model Milestone vs. Later System Scope

| Capability | First Model Milestone (Task 1) | Later Architecture (Future) |
|---|---|---|
| Image-based visible-person detection | **Yes** | Improve for disaster footage |
| Video frame extraction and detection | **Yes** | Real-time stream support |
| Bounding boxes and confidence | **Yes** | Enhanced visual review |
| Per-frame count | **Yes** | Command dashboard display |
| Track IDs and estimated clip count | **After detection baseline** | Tracking / re-identification research |
| Drone telemetry synchronization | No | Yes, with compatible hardware |
| Geographic / building localization | No | Research and field validation |
| Thermal analysis | No | Future research |
| Rescuer coordination and self-assignment | No | Later software module |
| Offline storage / synchronization | No | Later software module |
| Rescue handover record | No | Later software module |

---

## 6. Key Data Records (Conceptual)

- **MediaAsset:** `media_id`, file reference, capture time, metadata availability, drone/source information.
- **DetectionEvent:** `media_id`, frame number, timestamp, class, confidence, bounding box, model version.
- **Track:** `track_id`, `media_id`, first/last frame, observed trajectory, tracking-quality notes.
- **SurvivorCase:** `case_id`, linked detections, estimated location, verification status, search history, current status.
- **Rescuer:** `rescuer_id`, current/last-known location, availability, update timestamp.
- **Assignment:** `case_id`, `rescuer_id`/team ID, assignment status, claim time, version/lock information.
- **RescueHandover:** `case_id`, rescue time, rescue personnel, destination, handover confirmation.

> These are conceptual records. Database schemas should be designed only when the application implementation phase begins.

---

## 7. Safety, Reliability, and Data Principles

- Always show timestamps and uncertainty for estimated or stale locations.
- Distinguish model confidence from survivor medical condition or rescue priority.
- Never treat a missing detection as proof that no person is present.
- Never treat a detection as proof that a person is alive or injured.
- Preserve source footage and trace every detection to a specific frame and model version.
- Restrict access to operational location and identity information.
- Maintain an audit trail for all assignments and status changes.
- Validate models on representative drone/disaster footage before any operational use.

---

## 8. System Limitations and Future Scope

### Current Limitations
- **No Implemented End-to-End Application:** Only the architecture and Task 1 model plan are defined; backend APIs, databases, and mobile/web UIs are not yet built.
- **Visible-Line-of-Sight Only:** Initial AI detection relies on RGB imagery of visible people; occluded survivors under rubble cannot be detected by standard RGB models.
- **No Medical Assessment:** Bounding boxes and confidence scores do not indicate injury, consciousness, or vital signs.
- **Tracking Uncertainty:** Moving drone cameras and occlusions can cause Track ID switches or fragmented counts.
- **Localization Complexity:** Single-frame drone GPS coordinates do not provide exact target coordinates or building floor levels without full camera/terrain geometry.
- **Offline Constraints:** Disconnected field devices cannot receive real-time assignment locks until network connectivity is restored.

### Future Scope
- Live drone video and telemetry ingestion via supported drone SDKs.
- Camera-pose ray-casting and 3D building/floor-level localization.
- Multi-modal RGB + Thermal fusion for low-visibility search.
- Full Command Dashboard, Rescuer Mobile App, and conflict-aware offline synchronization.
- Mesh-radio or satellite communication fallback research.

---

## 9. Current Development Order

1. Establish the human-detection model baseline on drone images.
2. Prepare and audit the aerial dataset.
3. Fine-tune and evaluate the detector.
4. Add video inference and tracking/counting.
5. Freeze a reproducible model package.
6. **Only then** design the application API, frontend, database, mapping, and rescue coordination features.

---

## 10. Current Team Allocation (Proposed)

| Team Member | Main Responsibility |
|---|---|
| **Debajyoti** | Team lead, scope, architecture, milestones, integration, and review |
| **Arijit** | Pretrained detector baseline and image/video inference |
| **Radheshyam** | Dataset preparation, fine-tuning, evaluation, and tracking experiments |
| **Rajdeep** | Dataset provenance/licence/class audit and technical documentation/experiment log |

> Arijit and Radheshyam should contribute to one shared model pipeline with distinct responsibilities rather than building unrelated models.
