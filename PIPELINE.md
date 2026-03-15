# Pipeline Overview

This document describes the order in which scripts should be run to go from raw TCGA data
to a trained model. Each step lists its inputs, outputs, and the script to run.

---

## Phase 1 — Build Metadata Dictionaries

These two steps are independent of each other and can be run in either order.

### 1a. Parse slide metadata
**Script:** `scripts/preprocessing/preprocessing_metadata_script.py`
- **Input:** TCGA slide metadata JSON (`tcga_coad_slide_metadata` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_slide_metadata_slide_id.pkl`
  — slide-keyed dictionary with `patient_id`, `sample_submitter_id`, and `filename`

### 1b. Parse RNA-seq metadata
**Script:** `scripts/preprocessing/preprocessing_metadata_script.py` *(toggle commented lines)*
- **Input:** TCGA RNA-seq metadata JSON (`tcga_coad_rnaseq_metadata` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_rna-seq_metadata_aliquot_id.pkl`
  — aliquot-keyed dictionary with `patient_id`, `sample_submitter_id`, and `filename`

---

## Phase 2 — Enrich Slide Dictionary with Sample Sheet Data

**Script:** `scripts/preprocessing/preprocessing_sample_sheet_script.py`
- **Input:**
  - `data/metadata/tcga_coad_slide_metadata_slide_id.pkl` (from Step 1a)
  - Slide biospecimen TSV (`tcga_coad_slide_biospec_slide_tsv` in `directory_config.py`)
  - Sample biospecimen TSV (`tcga_coad_slide_biospec_sample_tsv` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl`
  — slide dictionary enriched with pathology fields (percent tumor cells, necrosis, etc.)
- **Note:** The save line is currently commented out in the script — uncomment it before running.

---

## Phase 3 — Add Gene Expression Data and Mechanosensation Scores

**Script:** `scripts/preprocessing/preprocessing_rnaseq_script.py`
- **Input:**
  - `data/metadata/tcga_coad_rna-seq_metadata_aliquot_id.pkl` (from Step 1b)
  - Raw RNA-seq `.tsv` files (`T7_4TB_TCGA_COAD_RNASEQ_DIR` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl`
  — aliquot dictionary enriched with TPM expression data and a `mechano_score` per aliquot

---

## Phase 4 — Tile Whole Slide Images

Run one of the following depending on whether you want to process one slide or all slides.

### 4a. Single slide (development / testing)
**Script:** `scripts/preprocessing/preprocessing_image_script.py`
- **Input:** One `.svs` file (path set directly in the script)
- **Output:** PNG tiles + `{slide_id}_metadata.json` saved under `data/tiles/{slide_id}/`

### 4b. All slides (full run)
**Script:** `scripts/preprocessing/preprocessing_create_all_image_tiles_script.py`
- **Input:**
  - `data/metadata/tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl` (from Step 2)
  - All `.svs` files in `T7_4TB_TCGA_COAD_SLIDE_DIR`
- **Output:** PNG tiles + `{slide_id}_metadata.json` for every slide, saved under
  `T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR/{patient_id}/{slide_id}/`

---

## Phase 5 — Build Master Patient Dictionary

**Script:** `scripts/preprocessing/preprocessing_invert_association_dictionary_script.py`
- **Input:**
  - `data/metadata/tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl` (from Step 2)
  - `data/metadata/tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl` (from Step 3)
  - Tiled image directories (from Step 4)
- **Output:** `data/compiled_patient_data/tcga_coad_master_patient_dictionary.pkl`
  — patient-keyed dictionary combining slide info (with tile paths) and gene expression data
- **Note:** The save line is currently commented out in the script — uncomment it before running.

---

## Phase 6 — Filter to Matched Primary Tumor Patients

**Script:** `scripts/preprocessing/filtering_patient_dictionary_script.py`
- **Input:** `data/compiled_patient_data/tcga_coad_master_patient_dictionary.pkl` (from Step 5)
- **Output:** `data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary.pkl`
  — patients who have at least one matched primary tumor slide + RNA-seq aliquot pair,
  with per-pair summary stats (tile count, average mechano_score)

---

## Phase 7 — Train ResNet50 + Random Forest Model

**Script:** `scripts/models/resnet50_script.py`
- **Input:** `data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary.pkl` (from Step 6)
- **Output:** Saved to `experiments/resnet50/run_{timestamp}/`:
  - `extracted_features.pkl` — ResNet50 2048-dim feature vectors for all tiles
  - `rf_model.pkl` — trained Random Forest regressor
  - `data_splits.pkl` — train/val/test split arrays
  - `correlation_results.pkl` — per-dimension Pearson correlations with mechano_score
  - `validation_results.pkl` — R², RMSE, MAE on the validation set
  - GradCAM overlay images for high/low mechanosensation tiles
- **Note:** Feature extraction and model training are controlled separately by commenting/uncommenting
  lines in `main()`. Re-runs can load a previously extracted `extracted_features.pkl` directly
  to skip the feature extraction step.

---

## Utility

**View any dictionary:** `scripts/preprocessing/preprocessing_view_association_dictionary_script.py`
— Swap in any `.pkl` filename to inspect its contents.
