# Pipeline Overview

This document describes the order in which scripts should be run to go from raw TCGA data
to a trained model. Each step lists its inputs, outputs, and the script to run.

**Running scripts:** run them as modules from the project root, with the virtual environment active:

```bash
python -m scripts.preprocessing.preprocessing_metadata_script --type slide
```

Add `--help` to see a script's options. Scripts with an `--overwrite` option stop if their output
already exists, unless you pass it. The two tiling scripts replace existing tiles without asking.

---

## Phase 1 — Build Metadata Dictionaries

These two steps are independent of each other and can be run in either order.

### 1a. Parse slide metadata
**Script:** `scripts/preprocessing/preprocessing_metadata_script.py`
- **Options:** `--type slide`, `--overwrite`
- **Input:** TCGA slide metadata JSON (`tcga_coad_slide_metadata` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_slide_metadata_slide_id.pkl`
  — slide-keyed dictionary with `patient_id`, `sample_submitter_id`, and `filename`

### 1b. Parse RNA-seq metadata
**Script:** `scripts/preprocessing/preprocessing_metadata_script.py`
- **Options:** `--type rnaseq`, `--overwrite`
- **Input:** TCGA RNA-seq metadata JSON (`tcga_coad_rnaseq_metadata` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_rna-seq_metadata_aliquot_id.pkl`
  — aliquot-keyed dictionary with `patient_id`, `sample_submitter_id`, and `filename`

---

## Phase 2 — Enrich Slide Dictionary with Sample Sheet Data

**Script:** `scripts/preprocessing/preprocessing_sample_sheet_script.py`
- **Options:** `--overwrite`
- **Input:**
  - `data/metadata/tcga_coad_slide_metadata_slide_id.pkl` (from Step 1a)
  - Slide biospecimen TSV (`tcga_coad_slide_biospec_slide_tsv` in `directory_config.py`)
  - Sample biospecimen TSV (`tcga_coad_slide_biospec_sample_tsv` in `directory_config.py`)
- **Output:** `data/metadata/tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl`
  — slide dictionary enriched with pathology fields (percent tumor cells, necrosis, etc.)

---

## Phase 3 — Add Gene Expression Data and Mechanosensation Scores

**Script:** `scripts/preprocessing/preprocessing_rnaseq_script.py`
- **Options:** `--overwrite`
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
- **Options:** `--overwrite`
- **Input:**
  - `data/metadata/tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl` (from Step 2)
  - `data/metadata/tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl` (from Step 3)
  - Tiled image directories (from Step 4)
- **Output:** `data/compiled_patient_data/tcga_coad_master_patient_dictionary.pkl`
  — patient-keyed dictionary combining slide info (with tile paths) and gene expression data
- **Note:** The external drive must be plugged in. The script stops without saving if it finds no tiles.

---

## Phase 6 — Filter to Matched Primary Tumor Patients

**Script:** `scripts/preprocessing/filtering_patient_dictionary_script.py`
- **Options:** `--overwrite`
- **Input:** `data/compiled_patient_data/tcga_coad_master_patient_dictionary.pkl` (from Step 5)
- **Output:** `data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary_log_zscore.pkl`
  — patients who have at least one matched primary tumor slide + RNA-seq aliquot pair,
  with per-pair summary stats (tile count, average mechano_score)
- **Note:** This step replaces each aliquot's `mechano_score` (mean TPM) with the average z-score of
  log2(TPM + 1), and keeps the original as `mechano_score_raw`.

---

## Phase 7 — Choose Training, Validation, and Test Patients

**Script:** `scripts/preprocessing/create_patient_split_script.py`
- **Options:** `--overwrite`
- **Input:** `data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary_log_zscore.pkl` (from Step 6)
- **Output:** `data/compiled_patient_data/tcga_coad_patient_split.json`
  — the patients in each set (80% training, 10% validation, 10% testing)
- **Note:** Only run this once. Every encoder and head uses the same saved split so that they can be compared,
  and replacing it can change the test patients.

---

## Phase 8 — Train ResNet50 + Random Forest Model

**Script:** `scripts/models/resnet50_script.py`
- **Options:** `--stages` (one or more of `extract`, `gradcam`, `train`), `--run`, `--output-run`, `--overwrite`
- **Input:**
  - `data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary_log_zscore.pkl` (from Step 6)
  - `data/compiled_patient_data/tcga_coad_patient_split.json` (from Step 7)
- **Output:** Saved to `experiments/resnet50/run_{timestamp}/`:
  - `extracted_features.pkl` — ResNet50 2048-dim feature vectors for all tiles
  - `rf_model.pkl` — trained Random Forest regressor
  - `data_splits.pkl` — train/val/test split arrays and the patients in each. All of a patient's tiles stay in one split
  - `correlation_results.pkl` — per-dimension Pearson correlations with mechano_score
  - `training_config.pkl` — Random Forest hyperparameters used
  - `validation_results.pkl` — R², RMSE, MAE, and Spearman correlation on the validation set, with one prediction per patient
  - GradCAM overlay images for high/low mechanosensation tiles
- **Note:** `extract` and `gradcam` need the external drive. `train` only needs a saved
  `extracted_features.pkl`; scores are looked up again from the patient dictionary.

```bash
# Everything, in a new timestamped run folder
python -m scripts.models.resnet50_script --stages extract gradcam train

# Train only, using features saved by an earlier run and saving to a new folder
python -m scripts.models.resnet50_script --stages train --run run_20251101_230746 --output-run run_20251101_230746_patient_split
```

---

## Utility

**View any dictionary:** `scripts/preprocessing/preprocessing_view_association_dictionary_script.py`
— Pass the name of any `.pkl` file in `data/metadata/` or `data/compiled_patient_data/`:

```bash
python -m scripts.preprocessing.preprocessing_view_association_dictionary_script tcga_coad_slide_metadata_slide_id.pkl
```
