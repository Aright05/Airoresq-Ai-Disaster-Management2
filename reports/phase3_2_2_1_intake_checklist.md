# Phase 3.2.2.1 — Lawful Dataset Intake Checklist (AeroResQ)

> **Mandatory Rule:** **No dataset is approved for training until its intended use and licensing permissions have been verified.** Unknown permissions must remain `UNVERIFIED`.

---

## 1. Required Intake Checklist (Per Dataset Candidate)

Before inspecting or preparing any downloaded dataset under `data/raw/human_detection/<dataset>/`, copy `data/manifests/human_detection/metadata_template.json` to `dataset_metadata.json` inside that dataset directory and complete every field:

- [ ] **Official source URL** (`official_source`)
- [ ] **Dataset name and version** (`dataset_name`, `dataset_version`)
- [ ] **Download/access date & method** (`access_date`, `access_method`)
- [ ] **Exact license name and version** (`license_name`, `license_version`)
- [ ] **License evidence URL** (`license_evidence_url`)
- [ ] **Academic/non-commercial permission** (`academic_non_commercial_status`)
- [ ] **Commercial-use permission** (`commercial_use_status`)
- [ ] **Modification and derivative-work conditions** (`modification_derivative_status`)
- [ ] **Model-training permission** (`model_training_status`)
- [ ] **Trained-weight distribution permission** (`weight_distribution_status`)
- [ ] **Attribution and share-alike obligations** (`attribution_obligation`, `share_alike_obligation`)
- [ ] **Original archive SHA-256** (`source_archive_hash`)

---

## 2. Candidate-Specific Reminders

- **VisDrone2019:** Exact release license remains `UNVERIFIED`; do not generalize mirror tags.
- **Okutama-Action:** `CC BY-NC-SA 3.0`; commercial use requires additional author permission.
- **HERIDAL:** Canonical license remains `UNVERIFIED`.
- **SARD:** Canonical license remains `UNVERIFIED`.

---

## 3. Validation Command

```powershell
.\ai_env\Scripts\python.exe scripts\validate_dataset_intake.py --dataset <dataset> --path data\raw\human_detection\<dataset> --archive <path_to_archive> --intended-use academic_research
```
