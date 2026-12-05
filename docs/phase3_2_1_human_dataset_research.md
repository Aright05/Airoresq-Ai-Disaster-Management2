# Phase 3.2.1 — Human Detection Dataset Research & Verification (AeroResQ)

**Phase:** Phase 3.2.1 — Research, Documentation & Feasibility Assessment Only  
**Scope:** Pipeline A (Aerial Potential Human Detection)  
**Hardware Target:** Windows 64-bit, Python 3.12.5, NVIDIA RTX 3050 Laptop GPU (6 GB VRAM), `ai_env/`

---

## 1. Research Objective

Evaluate and compare five aerial computer-vision datasets (**VisDrone**, **Okutama-Action**, **HERIDAL**, **SARD**, and **UAVDT**) to select a legally clear, technically feasible primary dataset and backup dataset for AeroResQ **Pipeline A (potential human/person detection from drone imagery and video)**.

> **Strict Integrity Rule:** No datasets were downloaded, no frameworks were installed, and no training was started. Unclear official licenses are explicitly marked `UNVERIFIED`.

---

## 2. Dataset-by-Dataset Findings

### 2.1 VisDrone (`VisDrone2019-DET` / `VisDrone-VID`)
1. **Official Source & Availability:** AISKYEYE team, Lab of Machine Learning and Data Mining, Tianjin University, China (`https://github.com/VisDrone/VisDrone-Dataset`). Publicly downloadable.
2. **Access Instructions:** Download links and evaluation toolkits are hosted via the official GitHub repository.
3. **License & Permitted Usage:** `UNVERIFIED — authoritative dataset-use terms required`. While `aiskyeye.com` and community mirrors reference non-commercial research / `CC BY-NC-SA 3.0`, the official GitHub repository (`https://github.com/VisDrone/VisDrone-Dataset`) does not contain an authoritative standalone `LICENSE` file covering all archives. Permission to download does **not** grant permission to redistribute, commercially deploy, or distribute trained weights.
4. **Academic vs. Commercial Use:** Academic research inspection: **Subject to official AISKYEYE terms**. Commercial use, source redistribution, and trained-weight distribution: **`UNVERIFIED` / Not Cleared**.
5. **Annotation Format:** Custom `.txt` per image/frame (`bbox_left, bbox_top, bbox_width, bbox_height, score, object_category, truncation, occlusion`). Easily convertible to YOLO/COCO format.
6. **Available Classes (12 total / 10 active):** `ignored`, `pedestrian`, `people`, `bicycle`, `car`, `van`, `truck`, `tricycle`, `awning-tricycle`, `bus`, `motor`, `others`.
7. **Person/Human Class:** **Yes** (`pedestrian` and `people`—distinguishing standing/walking vs. other postures).
8. **Bounding Boxes:** **Yes** (with truncation and occlusion flags).
9. **Image & Video Availability:** **Both** — 10,209 static images (8,629 in `VisDrone2019-DET` train/val/test-dev) and 288 video clips (261,908 frames) across 14 cities.
10. **Resolution & Scale:** High-resolution UAV imagery (typically around `2000×1500` px or HD/4K UAV outputs) with dense, small objects.
11. **Viewpoint & Altitude:** Oblique and nadir UAV camera perspectives at varying urban flight altitudes (exact per-clip altitude not standardized in all subsets).
12. **Disaster-Response / SAR Suitability:** Good for **small, dense, occluded aerial humans** and cross-frame tracking, though scenes are urban/suburban traffic rather than collapsed rubble or wilderness.
13. **Limitations & Domain Gaps:** Urban daylight bias; lacks injured/collapsed-structure disaster context; high native resolution requires resizing (`640×640`) or tiling for 6 GB VRAM.

### 2.2 Okutama-Action
1. **Official Source & Availability:** Official project site (`http://okutama-action.org/`) and GitHub (`https://github.com/miquelmarti/Okutama-Action`). Publicly downloadable.
2. **Access Instructions:** Download links and annotation scripts provided via the official site and GitHub repo.
3. **License & Permitted Usage:** **CC BY-NC-SA 3.0** (Creative Commons Attribution-NonCommercial-ShareAlike 3.0 Unported).
4. **Academic vs. Commercial Use:** Academic/non-commercial use: **Permitted**. Commercial use: **Not permitted** without separate authorization.
5. **Annotation Format:** Plain-text/CSV spatio-temporal tracking annotations (`Frame_ID, Track_ID, Xmin, Ymin, Xmax, Ymax, Action_Label(s)`), interpolated to 30 FPS from 10 FPS VATIC annotations.
6. **Available Classes:** 12 human action classes (`Reading`, `Drinking`, `Calling`, `Pushing`, `Carrying`, `Reaching`, `Hitting`, `Kicking`, `Running`, `Walking`, `Standing`, `Sitting`).
7. **Person/Human Class:** **Yes** (all bounding boxes are humans; can be mapped to a single `person` / `potential_human` class).
8. **Bounding Boxes:** **Yes** (with persistent `Track_ID`s).
9. **Image & Video Availability:** **Video sequences** — 43 minute-long fully annotated sequences at 30 FPS.
10. **Resolution & Scale:** Native 4K (`3840×2160`) and downscaled HD (`1280×720`) distributions.
11. **Viewpoint & Altitude:** UAV altitudes of **10–45 meters** AGL, camera angles **45°–90°**.
12. **Disaster-Response / SAR Suitability:** Useful for **non-standing human postures** (`Sitting`, `Running`, `Carrying`) and aerial tracking, though recorded in benign outdoor field settings rather than disaster zones.
13. **Limitations & Domain Gaps:** Small scene diversity (open field), no disaster rubble/debris, and small object scale becomes challenging above ~30 m altitude.

### 2.3 HERIDAL
1. **Official Source & Availability:** Created by University of Split (Croatia) with the Croatian Mountain Search and Rescue service; published in MDPI *Electronics* / *Remote Sensing* papers. No single standalone official raw-data download portal was confirmed; widely distributed via academic paper supplements and community mirrors (Roboflow Universe, Kaggle).
2. **Access Instructions:** Accessed via referenced academic paper links or community mirrors (e.g., Roboflow/Kaggle).
3. **License & Permitted Usage:** Community mirrors commonly list **CC BY 4.0** / **CC BY 3.0**, but the canonical official university release license could not be independently confirmed from a standalone official license file (`UNVERIFIED` for commercial use).
4. **Academic vs. Commercial Use:** Academic research: **Permitted** (with citation). Commercial use: **`UNVERIFIED`** (do not rely solely on mirror tags).
5. **Annotation Format:** Bounding boxes; community mirrors distribute YOLO `.txt`, COCO JSON, and Pascal VOC XML.
6. **Available Classes:** `person` / `human`.
7. **Person/Human Class:** **Yes**.
8. **Bounding Boxes:** **Yes**.
9. **Image & Video Availability:** **Static images** (no video tracking sequences).
10. **Resolution & Scale:** High-resolution raw UAS images (`4000×3000` px); often tiled into patches (`512×512` to `1024×1024`) for training.
11. **Viewpoint & Altitude:** Top-down / oblique wilderness UAV SAR imagery where humans occupy ~`0.1%–0.2%` of image area.
12. **Disaster-Response / SAR Suitability:** **High domain relevance** for wilderness/mountain SAR, tiny human targets, and partial occlusion by vegetation/rocks.
13. **Limitations & Domain Gaps:** No video sequences; `4000×3000` images require tiling/patching to avoid losing tiny targets at `640×640`; canonical license requires verification.

### 2.4 SARD (Search and Rescue Dataset)
1. **Official Source & Availability:** Introduced by Caputo et al. (AIxIA 2021, Springer LNCS, DOI `10.1007/978-3-031-08421-8_22`). Distributed primarily via community/research mirrors on Kaggle and Roboflow.
2. **Access Instructions:** Available through Kaggle/Roboflow dataset repositories derived from the Springer paper.
3. **License & Permitted Usage:** Community mirrors (Kaggle/Roboflow) tag it **MIT**, but the canonical upstream license from the authors' original release is **`UNVERIFIED`**.
4. **Academic vs. Commercial Use:** Academic research: **Permitted** (with citation). Commercial use: **`UNVERIFIED`** (cannot assume commercial rights solely from mirror tags).
5. **Annotation Format:** YOLO `.txt` / COCO / VOC on hosted mirrors.
6. **Available Classes:** Base variant: 1 class (`Human`/`Person`). Extended variant (SARD 2): 6 posture/action classes (`Running`, `Walking`, `Laying down`, `Seated`, `Stands`, `Not defined`).
7. **Person/Human Class:** **Yes**.
8. **Bounding Boxes:** **Yes**.
9. **Image & Video Availability:** **Static images** (~5,000–5,500+ images in standard hosted splits).
10. **Resolution & Scale:** Captured via DJI Phantom 4 high-resolution aerial cameras (exact native pixel dimensions vary by mirror split).
11. **Viewpoint & Altitude:** Bird's-eye / oblique drone perspective simulating lost, exhausted, or injured individuals.
12. **Disaster-Response / SAR Suitability:** **High SAR posture relevance** (includes `Laying down` and `Seated` poses in natural terrain).
13. **Limitations & Domain Gaps:** No video tracking sequences; canonical upstream license and exact native resolution consistency across mirrors require verification.

### 2.5 UAVDT (UAV Detection and Tracking)
1. **Official Source & Availability:** Du et al., ECCV 2018 / IJCV 2019. Distributed via academic benchmark portals (OpenDataLab, Zenodo/GitHub toolkits).
2. **Access Instructions:** Accessible via benchmark portals/Zenodo.
3. **License & Permitted Usage:** Official benchmark release is restricted to **academic, non-commercial research**.
4. **Academic vs. Commercial Use:** Academic: **Permitted**. Commercial: **Not permitted** (mirrors listing CC BY 4.0 / MIT do not override official author terms).
5. **Annotation Format:** Bounding boxes with weather, altitude, camera-view, and occlusion attributes.
6. **Available Classes:** **`car`**, **`truck`**, **`bus`** (vehicle-centric benchmark).
7. **Person/Human Class:** **No** — pedestrians/persons are **not** annotated.
8. **Bounding Boxes:** Yes (for vehicles only).
9. **Image & Video Availability:** 100 video sequences (~80,000 frames at 30 FPS).
10. **Resolution & Scale:** `1080×540` px JPEG frames.
11. **Viewpoint & Altitude:** Front-view, side-view, and bird's-eye urban traffic views.
12. **Disaster-Response / SAR Suitability:** **Not suitable for Pipeline A** because it contains zero human annotations.
13. **Limitations & Domain Gaps:** Vehicle-only dataset.

---

## 3. Official Source Links

- **VisDrone:** `https://github.com/VisDrone/VisDrone-Dataset`
- **Okutama-Action:** `http://okutama-action.org/` and `https://github.com/miquelmarti/Okutama-Action`
- **HERIDAL:** Published via MDPI *Electronics* / *Remote Sensing* (University of Split); community mirrors on Roboflow/Kaggle
- **SARD:** Springer LNCS `https://doi.org/10.1007/978-3-031-08421-8_22` (community mirrors on Kaggle/Roboflow)
- **UAVDT:** ECCV 2018 / IJCV 2019 benchmark (`https://github.com/dataset-ninja/uavdt` / OpenDataLab)

---

## 4. License Verification Table

| Dataset | Authoritative License Evidence | Access / Download | Academic Use | Source Redistribution | Commercial Deployment | Trained-Weight Distribution | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **VisDrone** | Official GitHub (`VisDrone/VisDrone-Dataset`) lacks a standalone `LICENSE` file; `aiskyeye.com` & mirrors reference non-commercial / `CC BY-NC-SA 3.0` | Publicly downloadable | Subject to AISKYEYE terms | **Not permitted / `UNVERIFIED`** | **Not permitted / `UNVERIFIED`** | **`UNVERIFIED`** (SA/NC implications) | **`UNVERIFIED` — authoritative dataset-use terms required** |
| **Okutama-Action** | Official project site (`okutama-action.org`) & GitHub (`miquelmarti/Okutama-Action`) state `CC BY-NC-SA 3.0` | Publicly downloadable | Permitted with attribution | Permitted only under `CC BY-NC-SA 3.0` | **Not permitted** (requires author permission) | **`UNVERIFIED`** (`SA` derivative terms) | **Verified (Non-Commercial Academic)** |
| **HERIDAL** | Official University of Split / MDPI papers; no standalone canonical `LICENSE` file confirmed | Paper links / mirrors | Permitted with citation | **`UNVERIFIED`** (mirror CC BY tags not authoritative) | **`UNVERIFIED`** | **`UNVERIFIED`** | **`UNVERIFIED`** |
| **SARD** | Springer LNCS paper (`10.1007/978-3-031-08421-8_22`); canonical upstream license not confirmed | Mirrors (Kaggle/Roboflow) | Permitted with citation | **`UNVERIFIED`** (mirror MIT tags do not cover upstream images) | **`UNVERIFIED`** | **`UNVERIFIED`** | **`UNVERIFIED`** |
| **UAVDT** | Official ECCV 2018 / IJCV 2019 benchmark terms restrict to non-commercial academic use | Benchmark portals | Permitted with citation | **`UNVERIFIED`** | **Not permitted** | **`UNVERIFIED`** | **Verified (Academic; Unsuitable for Pipeline A)** |

---

## 5. Annotation-Format Comparison

| Dataset | Native Format | YOLO Conversion Effort | Class Mapping for Pipeline A | Track IDs? |
| :--- | :--- | :--- | :--- | :--- |
| **VisDrone** | Custom `.txt` | Low (well-documented scripts) | Map `pedestrian` (1) + `people` (2) → `potential_human`; drop vehicle classes | Yes (`VID`) |
| **Okutama-Action** | Space/CSV `.txt` | Low–Medium | Collapse all 12 action classes → `potential_human` | Yes (`Track_ID`) |
| **HERIDAL** | XML / mirror YOLO `.txt` | Low | `person` → `potential_human` | No |
| **SARD** | Mirror YOLO `.txt` / COCO | Low | `Human` (or 6 poses) → `potential_human` | No |
| **UAVDT** | Custom `.txt` | N/A | **No human class** | Yes (vehicles) |

---

## 6. Dataset Suitability Comparison

| Dataset | Suitability Classification | Primary Reason |
| :--- | :--- | :--- |
| **VisDrone** | **Suitable** | Largest official UAV dataset with `pedestrian` + `people` bounding boxes, video tracking, and clear academic terms. |
| **Okutama-Action** | **Potentially suitable** | Clean 4K/720p UAV video with `Track_ID`s and diverse postures, but small scene diversity (open field). |
| **HERIDAL** | **Potentially suitable** | Best SAR-specific wilderness imagery, but static-only, `4000×3000` tiling required, and canonical commercial license `UNVERIFIED`. |
| **SARD** | **Not verified** (for license) / **Potentially suitable** (for SAR poses) | Strong SAR posture diversity (`Laying down`, `Seated`), but canonical upstream license is `UNVERIFIED`. |
| **UAVDT** | **Limited suitability** (Unsuitable for Pipeline A) | Vehicle-only (`car`, `truck`, `bus`); zero human annotations. |

---

## 7. Domain-Gap Analysis

1. **Urban vs. Disaster Rubble:** VisDrone and Okutama-Action depict clean urban streets or open fields—not collapsed concrete, floodwater, or smoke. Models trained on them may exhibit reduced recall when survivors are partially buried or surrounded by debris.
2. **Resolution vs. 6 GB VRAM:** HERIDAL (`4000×3000`) and VisDrone (`~2000×1500`) contain tiny humans (<20 px). Downscaling directly to `640×640` for RTX 3050 6 GB VRAM can erase tiny targets; training/evaluation must account for tiling or multi-scale augmentation while keeping `batch_size=1–4`.
3. **Human Verification Requirement:** Regardless of dataset, AI outputs must remain **potential human detections** (`verification_status='unreviewed'`) requiring operator review.

---

## 8. Recommended Technical Primary & Backup Candidates (Subject to License Evidence)

- **Technical Primary Candidate: VisDrone (`VisDrone2019-DET` + `VisDrone-VID` subset)**  
  - **Technical Reasons:** Official GitHub source, large scale (10,209 images + 288 videos), explicit `pedestrian` and `people` classes, small aerial target distribution, and feasible to train a nano/small model (`YOLOv8n`/`YOLO11n` at `640×640`) within 6 GB VRAM.  
  - **Legal Caveat:** Selected strictly as the **technical primary candidate**, **not** as a legally cleared dataset (`UNVERIFIED — authoritative dataset-use terms required`).
- **Technical Backup Candidate: Okutama-Action (720p / 4K)**  
  - **Technical Reasons:** 10–45 m drone altitudes, `45°–90°` angles, and `Sitting`/`Running`/`Track_ID` annotations that complement VisDrone for non-standing postures and video tracking evaluation.  
  - **Legal Caveat:** Official `CC BY-NC-SA 3.0` non-commercial license; subject to NC-SA compliance and author confirmation for any commercial or weight-distribution use.

---

## 9. License Evidence and Remaining Restrictions

- **Sources Consulted (Access Date: 2026-12-04):**
  - VisDrone GitHub (`https://github.com/VisDrone/VisDrone-Dataset`) and AISKYEYE (`https://aiskyeye.com/`)
  - Okutama-Action Project Site (`http://okutama-action.org/`) and GitHub (`https://github.com/miquelmarti/Okutama-Action`)
  - HERIDAL MDPI Papers (`https://www.mdpi.com/`)
  - SARD Springer Chapter (`https://doi.org/10.1007/978-3-031-08421-8_22`)
  - UAVDT Benchmark (`https://github.com/dataset-ninja/uavdt`)
- **Remaining Restrictions:**
  1. None of the five datasets are cleared for commercial deployment.
  2. Source images and annotations must **not** be redistributed in the AeroResQ repository.
  3. Community mirror licenses (e.g., Kaggle MIT, Roboflow CC BY 4.0) do **not** supersede canonical upstream image/annotation or trained-weight rights.

---

## 10. Unresolved Questions

1. Can authoritative VisDrone dataset-use terms be obtained from AISKYEYE before any full-scale training or weight distribution?
2. Will AeroResQ remain strictly non-commercial academic (permitting Okutama-Action `CC BY-NC-SA 3.0` with attribution), or is commercial readiness required in the future?
3. Should `VisDrone2019-DET` be filtered to **person-only** (`pedestrian` + `people`) for 6 GB VRAM feasibility?

---

## 11. Final Go / No-Go Recommendation for Phase 3.2.2

**Verdict: CONDITIONAL GO (Technical Inspection & Academic Prototype Only — Not Commercially Cleared)**  
- Dataset inspection in Phase 3.2.2 may proceed **only** with lawfully obtained sample data and applicable access terms.
- Do **not** redistribute source images or annotations.
- Record all unresolved permissions (`VisDrone` authoritative terms, `HERIDAL`/`SARD` canonical licenses, trained-weight `SA` implications) in the model/dataset card.
- Do **not** claim commercial readiness.
