# Histopathology Analysis

Correlating whole slide image features with mechanosensitive gene expression in TCGA-COAD
(colorectal adenocarcinoma) data. ResNet50 is used to extract 2048-dimensional feature vectors
from histopathology tiles, which are then correlated with a mechanosensation score derived from
RNA-seq TPM counts. A Random Forest regressor is trained to predict mechanosensation scores from
image features, and GradCAM is used to visualize which regions of a tile drive each prediction.

## Data

This project uses data from the [GDC Data Portal](https://portal.gdc.cancer.gov/):
- **Whole slide images** — TCGA-COAD `.svs` files
- **RNA-seq counts** — `rna_seq.augmented_star_gene_counts.tsv` files (TPM values)
- **Biospecimen metadata** — slide and sample TSVs from the GDC biospecimen browser

### External Drive

Raw data and processed tiles are stored on an external volume mounted at `/Volumes/T7_4TB`.
**This drive must be mounted before running any pipeline script.** The mount point is set as
`T7_4TB_DIR` in `directory_config.py` — update this if your drive is mounted at a different path.

The following live on the external drive:
- Raw `.svs` whole slide images
- Raw RNA-seq `.tsv` count files
- Slide and RNA-seq metadata `.json` files
- Biospecimen sample sheet `.tsv` files
- Processed image tiles (output of the tiling step)

Only pickled metadata dictionaries and model experiment outputs are stored locally within the
project directory.

## Setup

```bash
pip install -r requirements.txt
```

Requires [OpenSlide](https://openslide.org/download/) to be installed on your system before
installing the Python bindings.

## Project Structure

```
├── directory_config.py       # All data and experiment directory paths
├── geneset_config.py         # Mechanosensitive gene lists
├── training_config.py        # Random Forest hyperparameters
├── PIPELINE.md               # Step-by-step pipeline execution guide
├── scripts/
│   ├── preprocessing/        # One script per preprocessing step
│   └── models/               # Model training and evaluation scripts
├── src/
│   ├── preprocessing/        # Preprocessing logic (metadata, image, RNA-seq)
│   ├── models/               # ResNet50 feature extraction, GradCAM, Random Forest
│   └── utils/                # Shared utilities (device selection, pickling)
├── data/
│   ├── metadata/             # Pickled association dictionaries
│   ├── compiled_patient_data/# Master and filtered patient dictionaries
│   └── tiles/                # Extracted image tiles (development)
└── experiments/
    └── resnet50/             # Per-run model outputs, correlation results, GradCAM images
```

## Running the Pipeline

See [`PIPELINE.md`](PIPELINE.md) for the full step-by-step guide. At a high level:

1. Parse slide and RNA-seq metadata → `scripts/preprocessing/preprocessing_metadata_script.py`
2. Add pathology data from sample sheets → `scripts/preprocessing/preprocessing_sample_sheet_script.py`
3. Add gene expression and mechanosensation scores → `scripts/preprocessing/preprocessing_rnaseq_script.py`
4. Tile whole slide images → `scripts/preprocessing/preprocessing_create_all_image_tiles_script.py`
5. Build master patient dictionary → `scripts/preprocessing/preprocessing_invert_association_dictionary_script.py`
6. Filter to matched primary tumor patients → `scripts/preprocessing/filtering_patient_dictionary_script.py`
7. Train ResNet50 + Random Forest model → `scripts/models/resnet50_script.py`

## Configuration

| File | Purpose |
|------|---------|
| `directory_config.py` | Set all input data and output directory paths before running |
| `geneset_config.py` | Define which genes contribute to the mechanosensation score |
| `training_config.py` | Tune Random Forest hyperparameters (n_estimators, max_depth, etc.) |
