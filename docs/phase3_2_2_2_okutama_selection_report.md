# Phase 3.2.2.2 — Okutama-Action Dataset Selection & License Evidence Report (AeroResQ)

**Phase:** Phase 3.2.2.2 — Candidate Selection & License Evidence Verification  
**Deployment Scope:** Academic-only, non-commercial B.Tech final-year project  
**Training Approval Status:** **NOT APPROVED (`approved_for_training: false`)** — Model-training and trained-weight distribution permissions remain **`UNVERIFIED`**.

---

## 1. Why Okutama-Action Matches Aerial Human Detection

Okutama-Action (`https://okutama-action.org/`) is a drone-captured aerial video dataset (distinct from the separate *Okutama-Swiss* segmentation dataset) that directly aligns with AeroResQ Pipeline A's technical requirements:
- **Aerial Viewpoint & Altitude:** Captured from UAVs at 10–45 m AGL and 45°–90° camera angles.
- **Supported Task & Annotations:** Explicitly supports **pedestrian detection** with bounding-box annotations and persistent `Track_ID`s across 43 annotated one-minute video sequences (12 human action classes, including `Sitting`, `Running`, `Walking`, `Standing`, `Carrying`).
- **Staged Sample Availability:** Offers a manageable **540 MB sample** (1 4K video + labels) before committing to the **5.3 GB** 720p training set or **1.5 GB** 720p test set.

---

## 2. Dataset Structure & Annotation Format

- **Official Scale:** 43 one-minute video sequences; 12 action classes; bounding-box annotations with `Frame_ID` and `Track_ID`.
- **Distributions:** 540 MB 4K sample, 5.3 GB 720p train set, and 1.5 GB 720p test set.
- **Format:** Plain-text/CSV spatio-temporal annotations (`Track_ID`, `Xmin`, `Ymin`, `Xmax`, `Ymax`, `Frame_ID`, `Action_Label(s)`), already supported by `src/aeroresq/dataset_inspection/annotation_parsers/okutama.py`.

---

## 3. Strengths & Limitations

### Strengths
- Clear official website (`https://okutama-action.org/`) and explicit `CC BY-NC-SA 3.0` license (`https://creativecommons.org/licenses/by-nc-sa/3.0/`).
- Includes non-standing human postures (`Sitting`, `Running`, `Carrying`) and `Track_ID`s for video tracking.
- Provides an official 540 MB sample for low-bandwidth, low-disk verification.

### Limitations
- Open-field outdoor setting without collapsed buildings, disaster debris, or smoke.
- Human scale becomes very small above ~30 m altitude.
- Small scene diversity compared to urban multi-city benchmarks.

---

## 4. Licensing Findings & Unresolved Legal Questions

- **License:** Creative Commons Attribution-NonCommercial-ShareAlike 3.0 Unported (`https://creativecommons.org/licenses/by-nc-sa/3.0/`).
- **Academic / Non-Commercial Use:** Permitted subject to `CC BY-NC-SA 3.0` conditions.
- **Commercial Use:** **Prohibited** under this license without additional permission.
- **Attribution & ShareAlike:** Attribution is required; ShareAlike applies to distributed adaptations. Modification is allowed subject to license conditions; redistribution of the original dataset is subject to the original license and notices.
- **Privacy & Publicity:** Additional privacy, publicity, and other rights require separate consideration where applicable.
- **Unresolved Permissions (`UNVERIFIED`):**
  - **Model training permission:** `UNVERIFIED` pending specific confirmation or documented legal assessment.
  - **Trained-weight distribution permission:** `UNVERIFIED` pending specific confirmation or documented legal assessment.
  - *We do NOT claim that `CC BY-NC-SA 3.0` explicitly authorizes AI model training or trained-weight distribution.*

---

## 5. GPU & RAM Considerations (RTX 3050 6 GB / ~3 GB Free RAM)

- Using the **540 MB sample** first avoids filling disk or exhausting ~3 GB free system RAM.
- For future inspection/evaluation, **720p (`1280×720`)** sequences are far more memory-friendly than 4K (`3840×2160`), and frames must be streamed sequentially at `imgsz=640`, `batch_size=1`.

---

## 6. Comparison with VisDrone2019, HERIDAL, and SARD

| Candidate | Technical Fit | Official License Evidence | Why Selected / Not Selected at This Stage |
| :--- | :--- | :--- | :--- |
| **Okutama-Action** | Strong (UAV video, bounding boxes, `Track_ID`, 540 MB sample) | Explicit `CC BY-NC-SA 3.0` on `https://okutama-action.org/` | **Selected as first candidate** for lawful sample intake & license verification due to explicit official license URL and 540 MB sample. |
| **VisDrone2019** | Strongest scale (10,209 images, 288 videos) | **`UNVERIFIED`** (no standalone `LICENSE` file in official GitHub repo) | **Not selected now:** Authoritative dataset-use terms remain `UNVERIFIED`. |
| **HERIDAL** | Best wilderness SAR relevance (`4000×3000` images) | **`UNVERIFIED`** canonical upstream license | **Not selected now:** Canonical license unverified; mirror tags not authoritative. |
| **SARD** | Strong SAR posture diversity | **`UNVERIFIED`** canonical upstream license | **Not selected now:** Canonical upstream license unverified; mirror MIT tags not authoritative. |

---

## 7. Small Sample Intake Plan & CLI Compatibility Note

1. **Manual Download:** Lawfully download only the **540 MB sample** from `https://okutama-action.org/` into `data/raw/human_detection/okutama/` (excluded from Git via `.gitignore`).
2. **Hash Recording:** Compute and record the real archive SHA-256 using `validate_dataset_intake.py --archive ...` (never fabricate `source_archive_hash` beforehand).
3. **Exact CLI Limitation Identified (No Code Modified):**  
   The existing CLI (`scripts/inspect_human_dataset.py` → `inspect_dataset_directory`) expects **pre-extracted image files** (`.jpg`/`.png`) paired by filename stem with `.txt`/`.csv` annotation files. It does **not** automatically unpack `.zip`/`.tar.gz` archives or extract frames from `.mp4`/`.avi` video files, and Okutama-Action uses sequence-level video annotations (`Frame_ID` per row) rather than one `.txt` file per image stem. Therefore, inspecting the 540 MB video sample with the current CLI requires either extracting frames first (outside the raw archive) or adding a video-sequence adapter in a future phase—this limitation is documented here rather than modifying existing functionality.
