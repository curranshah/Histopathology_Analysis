import os

# Define the project root directory
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Define the major project directories
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")
EXPERIMENTS_DIR = os.path.join(PROJECT_ROOT, "experiments")

# Define the local data subdirectories
METADATA_DATA_DIR = os.path.join(DATA_DIR, "metadata")
TEST_IMAGES_DATA_DIR = os.path.join(DATA_DIR, "test_images")
TILES_DATA_DIR = os.path.join(DATA_DIR, "tiles")
COMPILED_PATIENT_DATA_DIR = os.path.join(DATA_DIR, "compiled_patient_data")

# Define the experiments sub-directories
RESNET50_EXPERIMENTS_DIR = os.path.join(EXPERIMENTS_DIR, "resnet50")

# Define external volumes
T7_4TB_DIR = os.path.join('/Volumes', 'T7_4TB')

# Define the TCGA-COAD and TCGA-READ directories
T7_4TB_TCGA_COAD_DIR = os.path.join(T7_4TB_DIR, "TCGA-COAD")
T7_4TB_TCGA_READ_DIR = os.path.join(T7_4TB_DIR, "TCGA-READ")

# Define the slide directories
T7_4TB_TCGA_COAD_SLIDE_DIR = os.path.join(T7_4TB_TCGA_COAD_DIR, "Diagnostic+Imaging_Slides")
T7_4TB_TCGA_READ_SLIDE_DIR = os.path.join(T7_4TB_TCGA_READ_DIR,"Diagnostic+Imaging_Slides")

# Define the slide metadata files
tcga_coad_slide_metadata = os.path.join(T7_4TB_TCGA_COAD_DIR, "TCGA-COAD_metadata_repository_diagnostic+tissue_slides.json")
tcga_read_slide_metadata = os.path.join(T7_4TB_TCGA_READ_DIR, "TCGA-READ_metadata_repository_diagnostic+tissue_slides.json")

# Define the slide biospecimen sample sheet directories
T7_4TB_TCGA_COAD_SLIDE_BIOSPEC_DIR = os.path.join(T7_4TB_TCGA_COAD_DIR, "TCGA-COAD_biospecimen_diagnostic+tissue_slides")
T7_4TB_TCGA_READ_SLIDE_BIOSPEC_DIR = os.path.join(T7_4TB_TCGA_READ_DIR, "TCGA-READ_biospecimen_diagnostic+tissue_slides")

# Define the slide biospecimen sample sheets
tcga_coad_slide_biospec_sample_tsv = os.path.join(T7_4TB_TCGA_COAD_SLIDE_BIOSPEC_DIR, "sample.tsv")
tcga_coad_slide_biospec_slide_tsv = os.path.join(T7_4TB_TCGA_COAD_SLIDE_BIOSPEC_DIR, "slide.tsv")
tcga_read_slide_biospec_sample_tsv = os.path.join(T7_4TB_TCGA_READ_SLIDE_BIOSPEC_DIR, "sample.tsv")
tcga_read_slide_biospec_slide_tsv = os.path.join(T7_4TB_TCGA_READ_SLIDE_BIOSPEC_DIR, "slide.tsv")

## RNA-seq

# Define the RNA-seq directories
T7_4TB_TCGA_COAD_RNASEQ_DIR = os.path.join(T7_4TB_TCGA_COAD_DIR, "RNA-seq")
T7_4TB_TCGA_READ_RNASEQ_DIR = os.path.join(T7_4TB_TCGA_READ_DIR,"RNA-seq")

# Define the RNA-seq metadata files
tcga_coad_rnaseq_metadata = os.path.join(T7_4TB_TCGA_COAD_DIR, "TCGA-COAD_metadata_rna-seq.json")
tcga_read_rnaseq_metadata = os.path.join(T7_4TB_TCGA_READ_DIR, "TCGA-READ_metadata_rna-seq.json")


## Processed Image Tiles
# Define tiled images directory

T7_4TB_PROCESSED_TILES_DIR = os.path.join(T7_4TB_DIR, "Processed_Tiles")
T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR = os.path.join(T7_4TB_PROCESSED_TILES_DIR, "TCGA-COAD")
T7_4TB_TCGA_READ_PROCESSED_TILES_DIR = os.path.join(T7_4TB_PROCESSED_TILES_DIR, "TCGA-READ")
