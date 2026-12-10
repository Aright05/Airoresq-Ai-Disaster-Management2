# AIRORESq — Model-First Development Plan

**Document status:** Draft v0.1  
**Purpose:** Give the four-member team a practical, step-by-step order of work for building and validating the first AI Human Detection Engine (**Task 1**) before developing the frontend or backend application.

---

## 1. First Objective: Build a Working Human-Detection Engine

The first prototype must accept an **input drone image or video** and produce:

- A copy of the image or video with **bounding boxes** around detected people.
- A **confidence score** for each detection.
- The **number of visible detections** in each processed frame (`current_frame_count`).
- For video, a **timestamp and frame number** for every detection.
- Later in this plan, a **tracking ID** for each tracked object and an estimated count of tracks observed in the clip (`unique_track_ids_seen`).

> **Important:** This is a computer-vision object-detection problem, not an SLM/LLM problem.

![Aerial Human Detection with Bounding Boxes](../img/aerial_human_detection.png)
*Figure 1: Target visual output for the Task 1 Human Detection Engine—showing aerial drone imagery overlaid with bounding boxes, `person` class labels, confidence scores, frame number, and per-frame detection count.*

### Version 1 Is Deliberately Limited To
- Visible-person detection in drone images and video.
- Bounding-box visualization.
- Frame-by-frame detection counts.
- Saving annotated output and structured results (CSV/JSON).

### Not Part of the First Model
- Detecting an isolated hand or other body part reliably.
- Deciding whether someone is injured, unconscious, or alive.
- Estimating a building floor or exact GPS location.
- Thermal-image interpretation.
- Rescue-priority decisions or rescuer assignment.
- React UI, FastAPI, PostgreSQL, or live-drone integration.

> Those are later modules. A person detector must never be presented as a medical or life-status detector.

---

## 2. Candidate Model Selection and Licensing Gate

Run a small, fair comparison before committing to a single detector:

1. **YOLO26n** — A lightweight Ultralytics detection candidate with an integrated video-tracking workflow.
2. **RF-DETR Nano** — An alternative transformer-based detector whose official repository lists the package and Nano detection model under Apache 2.0.

Use the **same test images, video clips, input image size, and evaluation procedure** for both candidates. Compare small-person detection quality, precision, recall, inference speed, hardware requirements, and ease of training.

| Criterion | YOLO26n | RF-DETR Nano |
|---|---|---|
| **Architecture family** | Lightweight YOLO detector | DETR-based detector |
| **Integrated tracking** | Built-in Ultralytics tracking workflow | Paired with external tracker (e.g., BoT-SORT / ByteTrack) |
| **Licence** | AGPL-3.0 or Enterprise commercial licence | Apache 2.0 (verify exact checkpoint & dependencies) |
| **Evaluation focus** | Small-person recall, FPS, precision, ease of fine-tuning | Small-person recall, FPS, precision, ease of fine-tuning |

### Licensing Gate — Do Not Skip
- **Ultralytics YOLO:** Ultralytics states that its YOLO code and models use AGPL-3.0 or an Enterprise commercial licence. Its licensing guidance notes that private/proprietary projects and commercial products may require an Enterprise licence unless the project meets AGPL requirements. Check current terms before using YOLO in a private repository or product.
- **RF-DETR:** The official repository lists the `rfdetr` package and Nano/Small/Medium/Large detection models under Apache 2.0. Verify the licence of the exact package, checkpoint, and all dependencies used.
- **Dataset Rights Are Separate:** The VisDrone data-protection page describes academic-use-only distribution and a CC BY-NC-SA 3.0 licence. Treat it as research-only unless the dataset owners grant other permission. Do not assume a model trained on it can be used commercially.

The team should record the final model choice and a licence note in `docs/ai/model-selection.md`. *(This is a technical planning note, not legal advice.)*

**References:**
- [YOLO26 documentation](https://docs.ultralytics.com/models/yolo26/)
- [Ultralytics licensing](https://www.ultralytics.com/license)
- [RF-DETR repository and licence](https://github.com/roboflow/rf-detr)
- [VisDrone dataset repository](https://github.com/VisDrone/VisDrone-Dataset)
- [VisDrone privacy and copyright terms](https://aiskyeye.com/data-protection/)

---

## 3. Recommended Technology Stack

| Purpose | Technology | Use in This Phase |
|---|---|---|
| **Main language** | Python 3.11 or 3.12 | Keep one consistent Python version across the team |
| **Deep learning** | PyTorch | Model training, fine-tuning, and inference |
| **Detector candidates** | YOLO26n / RF-DETR Nano | Compare on identical data, then select one |
| **Image / video I/O** | OpenCV | Read video frames, draw overlays, write annotated MP4s |
| **Dataset inspection / annotation** | CVAT | Inspect ground-truth labels and annotate permitted footage |
| **Tracking (later in this plan)** | BoT-SORT or ByteTrack-compatible tracker | Associate detections across moving-camera frames |
| **Evaluation** | Python, pandas, Matplotlib | Compute metrics, tables, and validation plots |

> Do **not** add a web framework or database during the first model milestone.

---

## 4. Dataset Plan

### Primary Research Benchmark: VisDrone
VisDrone is suitable for initial aerial-view person-detection experiments because it contains drone-captured images and video, with labels including `pedestrian` and `people`.

For the first prototype, decide and document whether both human-related labels are mapped into one project class called `person`. VisDrone distinguishes `pedestrian` from `people` by posture, so do not silently discard either class—preserve the original labels in the dataset notes.

![VisDrone-Style Aerial Dataset Annotation Inspection](../img/dataset_annotation_example.png)
*Figure 2: Example of inspecting aerial dataset ground-truth bounding boxes (`pedestrian` and `people`) in a CVAT-style annotation viewer before training.*

### Recommended Dataset Preparation Order
1. **Audit & Document:** Rajdeep records the dataset source, download details, size, classes, annotation format, and licence.
2. **Visual Inspection:** Inspect sample images and their ground-truth bounding boxes before training.
3. **Official Splits:** Use the official `train` / `validation` / `test-dev` splits. Do **not** randomly split adjacent frames from the same video into both training and test sets.
4. **Ignored Regions:** Keep ignored regions and excluded categories handled according to the dataset's annotation guidance.
5. **Storage Hygiene:** Keep original dataset files out of Git unless redistribution is explicitly permitted; store data locally or in approved shared storage.
6. **Reality Check:** Prepare a small separate set of permitted disaster-like drone footage for validation. Do not claim VisDrone alone represents collapsed buildings or disaster scenes.

VisDrone reference: [official repository](https://github.com/VisDrone/VisDrone-Dataset). Review dataset terms before any non-academic or commercial use.

---

## 5. Model Development Pipeline (Step-by-Step)

The diagram below shows the end-to-end build sequence for Task 1. Complete each stage in order before moving to the next.

```mermaid
flowchart LR
    S1["1. Reproducible<br/>Python/PyTorch Env"] --> S2["2. Pretrained<br/>Baseline Inference"]
    S2 --> S3["3. Aerial Dataset<br/>Prep & Label Check"]
    S3 --> S4["4. Fine-Tune<br/>Selected Detector"]
    S4 --> S5["5. Evaluate<br/>(mAP, Recall, FPS)"]
    S5 --> S6["6. Image & Video<br/>CLI Inference"]
    S6 --> S7["7. Multi-Object<br/>Tracking & Counting"]
    S7 --> S8["8. Freeze Model<br/>Milestone"]

    style S1 fill:#e3f2fd,stroke:#1565c0
    style S2 fill:#e3f2fd,stroke:#1565c0
    style S3 fill:#fff8e1,stroke:#f57f17
    style S4 fill:#fff8e1,stroke:#f57f17
    style S5 fill:#fce4ec,stroke:#c2185b
    style S6 fill:#e8f5e9,stroke:#2e7d32
    style S7 fill:#e8f5e9,stroke:#2e7d32
    style S8 fill:#ede7f6,stroke:#4527a0,stroke-width:2px
```

### Step 1 — Prepare One Reproducible Model Environment
- **Work:** Create a Python virtual environment, install PyTorch, the chosen model framework, and OpenCV, and record exact package versions.
- **Deliverables:**
  - `ai/requirements.txt` or an environment lock file.
  - `ai/README.md` with setup and run instructions.
  - A short environment test confirming that the model imports and runs on one sample image.
- Do not let team members use different, unrecorded package setups.

### Step 2 — Run Pretrained-Model Baseline Inference
- **Work:** Before training anything, run each candidate's pretrained checkpoint (`YOLO26n` and `RF-DETR Nano`) on the same small sample of drone images and short clips.
- **Deliverables:**
  - Annotated sample images.
  - One annotated sample video per candidate (if video inference is supported).
  - A comparison table recording missed people, false detections, confidence, processing speed, and hardware.
- This establishes whether the general pretrained model works on aerial footage and provides a baseline to improve upon.

### Step 3 — Prepare the Aerial Dataset
- **Work:** Inspect VisDrone annotations, document the class mapping (`pedestrian` / `people` → `person`), convert annotations into the selected framework's format, and visually verify that bounding boxes align with images.
- **Deliverables:**
  - Dataset configuration file.
  - Class mapping note.
  - A visual label-check sheet containing sample images with ground-truth boxes.
  - Dataset source/licence record.
- Do not begin long training runs until labels have been visually checked.

### Step 4 — Fine-Tune the Chosen Detector
- **Work:** Fine-tune the selected pretrained detector on the permitted training split. Start with a manageable input size and short sanity-check run to confirm the pipeline works; then run a properly recorded training experiment. If small people are missed, test a larger input resolution only if compute allows.
- **Deliverables:**
  - Trained checkpoint (e.g., `best.pt` or framework equivalent).
  - Training log and configuration.
  - Loss and validation plots.
  - Exact model/framework version and dataset split used.
- Do not commit large checkpoints or datasets directly to Git; record their version/hash and store them in approved shared storage.

### Step 5 — Evaluate the Detector
Evaluate on a **held-out split** not used for tuning, plus separate permitted drone footage resembling the intended operating environment.

**Record at minimum:**
- Precision and recall.
- `mAP@0.5` and `mAP@0.5:0.95` where supported.
- Inference speed (FPS or milliseconds per frame) on named hardware.
- Examples of false positives and missed people.
- Count error on manually checked frames.

For rescue support, report **missed-person examples** clearly—a single overall accuracy number is not enough. Do not claim operational reliability without appropriate field validation.

- **Deliverables:** `evaluation_report.md`, metric files, and example predictions.

### Step 6 — Build the Image and Video Inference Program
- **Work:** Create command-line scripts that run the selected checkpoint on one image or one video without any frontend.
- **Deliverables:**
  - `detect_image.py`
  - `detect_video.py` (using OpenCV to read frames and write annotated MP4 output)
  - Annotated image output and annotated MP4 output.
  - A CSV or JSON file containing frame number, timestamp, class, confidence, and bounding-box coordinates.
- At this stage, a terminal command is enough; no browser interface is needed.

### Step 7 — Add Multi-Object Tracking and Counting
Only after frame-by-frame detection works consistently, add video tracking.

For moving drone-camera footage, test **BoT-SORT** first because its camera-motion compensation is designed for moving-camera scenes; compare with **ByteTrack** if useful. Choose the best tracker using your own drone clips, not by assumption.

![Multi-Frame Video Tracking and Counting](../img/video_tracking_ids.png)
*Figure 3: Multi-object tracking across consecutive moving-drone frames (`Frame t`, `Frame t+1`, `Frame t+2`), assigning persistent Track IDs (`ID: 07`, `ID: 12`, `ID: 15`) while separating per-frame count from estimated clip-level unique Track IDs.*

Keep these two numbers strictly separate:
- `current_frame_count`: Number of people detected in the current frame.
- `unique_track_ids_seen`: Number of track IDs observed during the video.

> `unique_track_ids_seen` is an **estimate**, not a guaranteed count of distinct real people. Occlusion, camera motion, missed detections, and ID switches can split one person into multiple tracks or merge tracks incorrectly.

- **Deliverables:**
  - Annotated video with bounding boxes and track IDs.
  - Per-frame count and track-ID log.
  - Summary of estimated tracks observed.
  - Short report of ID switches and missed tracks found during manual review.

Any future application reset button should reset the current video/session counters only; it must never delete training data or model weights.

### Step 8 — Freeze the First Model Milestone
The milestone is complete when another team member can follow the README and:
1. Set up the environment.
2. Run detection on a test image.
3. Run detection on a test video.
4. Obtain an annotated output video.
5. Inspect a structured prediction file.
6. Reproduce the reported evaluation on the documented test split.

Only after freezing this milestone should the team plan model APIs and the frontend.

---

## 6. Expected Output Format

### Example Annotated Video Overlay
```text
AIRORESq | HUMAN DETECTION
Frame: 000248        Time: 00:00:08.27

Person | Track ID: 07 | Confidence: 0.91
Person | Track ID: 12 | Confidence: 0.86
Person | Track ID: 15 | Confidence: 0.79

People detected in this frame: 3
Track IDs observed in this clip: 15 (estimate)
```

The video should show a coloured bounding box around each visible detection. The colour is only a visual label; it must not imply injury severity or medical condition.

### Example Structured Detection Record
```json
{
  "video": "sample_drone_clip.mp4",
  "frame_number": 248,
  "timestamp_seconds": 8.27,
  "class": "person",
  "confidence": 0.91,
  "bbox_xyxy": [412, 188, 456, 263],
  "track_id": 7
}
```
*This is an illustrative output schema, not a real detection result.*

---

## 7. Team Responsibilities

| Person | Responsibility | Required Evidence of Progress |
|---|---|---|
| **Debajyoti (Team Lead)** | Own scope, architecture, milestones, integration, and review; keep one agreed model pipeline | Approved decisions, weekly milestone review, and integrated demo |
| **Arijit** | Build pretrained detector inference for images and videos; produce first annotated outputs | Runnable scripts and sample annotated outputs |
| **Radheshyam** | Prepare/fine-tune the selected detector, evaluate it, and test tracking | Training configuration, checkpoint, metrics, and tracking comparison |
| **Rajdeep** | Dataset source/licence/class audit and technical documentation/experiment log | Dataset comparison note, class mapping, licence record, and updated docs |

> Arijit and Radheshyam should work on one shared pipeline with clear module ownership, not build two unrelated systems. The model choice should be agreed with the team lead after the comparison experiment.

---

## 8. Suggested Model-Only Repository Structure

```text
AIRORESq/
├── docs/
│   └── ai/
│       ├── model-selection.md
│       ├── dataset-notes.md
│       └── evaluation-report.md
├── ai/
│   ├── src/
│   │   ├── detect_image.py
│   │   ├── detect_video.py
│   │   ├── track_video.py
│   │   └── evaluate.py
│   ├── configs/
│   ├── requirements.txt
│   └── README.md
├── .gitignore
└── README.md
```

Keep large datasets, raw videos, training runs, and model checkpoints out of ordinary Git commits unless the team has configured suitable storage (e.g., Git LFS or approved shared storage) and the relevant licences permit it.

---

## 9. Final Guidance

Build strictly in this order:

**Baseline Detection → Aerial Dataset Preparation → Fine-Tuning → Evaluation → Video Inference → Tracking & Counting → Model Milestone Freeze**

Do **not** build the frontend first. Do **not** add floor estimation, GPS localization, thermal analysis, or rescue assignment to the first model milestone—those features depend on separate data, sensors, geometry, and validation work.
