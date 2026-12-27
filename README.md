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
│   ├── encoders/             # Models that turn tiles into features (ResNet50), GradCAM
│   ├── heads/                # Models that predict scores from image features (Random Forest)
│   ├── training/             # Patient split, score lookup, training, evaluation (shared by all heads)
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
7. Choose training, validation, and test patients → `scripts/preprocessing/create_patient_split_script.py`
8. Train ResNet50 + Random Forest model → `scripts/models/resnet50_script.py`

## Configuration

| File | Purpose |
|------|---------|
| `directory_config.py` | Set all input data and output directory paths before running |
| `geneset_config.py` | Define which genes contribute to the mechanosensation score |
| `training_config.py` | Tune Random Forest hyperparameters (n_estimators, max_depth, etc.) |

## Known Limitations

- **No stain normalization.** Tiles are used with their original colors. TCGA slides come from many
  hospitals with different staining and scanners, so the ResNet50 features may partly reflect where a
  slide was prepared instead of its biology. The ImageNet normalization applied before ResNet50 only
  rescales pixel values with fixed constants; it does not correct for stain differences.
- **No tile quality filtering.** Tiles are kept based on tissue coverage alone (a brightness threshold),
  so blurry tiles, folds, and pen marks are not removed.
- **No magnification check.** All slides are tiled at pyramid level 1 without comparing their scan
  magnification, so tissue scale may vary between slides.
