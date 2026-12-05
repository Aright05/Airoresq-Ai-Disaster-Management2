# Phase 3.2.2.1 — Lawful Dataset Intake & Verification Report (AeroResQ)

**Phase:** Phase 3.2.2.1 — Dataset Intake & Licensing Verification Workflow  
**Status:** Implemented & Verified (Synthetic Intake Tests Passed; No Real Dataset Approved Yet)

> **Policy Statement:** **No dataset is approved for training until its intended use and licensing permissions have been verified.**

---

## 1. Summary of Implemented Workflow

1. **Expanded Metadata Template (`data/manifests/human_detection/metadata_template.json`) & Schema (`src/aeroresq/dataset_inspection/metadata.py`):**
   - Added full provenance and permission tracking: `dataset_name`, `dataset_version`, `official_source`, `access_date`, `access_method`, `license_name`, `license_version`, `license_evidence_url`, `academic_non_commercial_status`, `commercial_use_status`, `modification_derivative_status`, `model_training_status`, `redistribution_status`, `weight_distribution_status`, `attribution_obligation`, `share_alike_obligation`, `permission_verified`, `source_archive_hash`, and `notes`.
   - Unknown permissions default to `UNVERIFIED`.
2. **Non-Destructive Intake Validator (`src/aeroresq/dataset_inspection/intake_validator.py`) & CLI (`scripts/validate_dataset_intake.py`):**
   - Rejects missing provenance fields and contradictory permissions (e.g., `permission_verified=True` without `license_evidence_url`, or `commercial_use_status="PERMITTED"` paired with a `NonCommercial` license).
   - Enforces that `UNVERIFIED` permissions can **never** result in `approved_for_training=True`.
   - Computes and verifies archive SHA-256 checksums in 1 MB chunks without modifying source archives.
3. **Git Exclusion Preserved:** `data/raw/` and `data/processed/` remain excluded in `.gitignore`, while `data/manifests/human_detection/metadata_template.json` remains tracked in Git.

---

## 2. Candidate Dataset Licensing Status (Kept Strictly Separate)

| Candidate | Current License Status | Training Approval |
| :--- | :--- | :--- |
| **VisDrone2019** | Exact release license remains **`UNVERIFIED`** | **Not approved** |
| **Okutama-Action** | **`CC BY-NC-SA 3.0`** (academic/non-commercial; commercial requires additional permission) | **Not approved** until local `dataset_metadata.json` & archive are verified |
| **HERIDAL** | Canonical license remains **`UNVERIFIED`** | **Not approved** |
| **SARD** | Canonical license remains **`UNVERIFIED`** | **Not approved** |

---

## 3. Test Execution Results

- **AI Test Suite (`ai_env\Scripts\pytest.exe tests_ai -v`):** **26 passed, 0 failed** (including 5 new intake validation tests in `tests_ai/dataset_inspection/test_intake_validation.py`).
- **Backend Regression Suite (`backend\.venv\Scripts\pytest.exe backend\tests -q`):** **49 passed, 0 failed**.
- **Environment:** Python `3.12.5`, `ai_env` & `backend/.venv` unchanged (zero packages installed).
