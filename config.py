import os

# Define the project root directory
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Define the major project directories
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")

# Define the local data subdirectories
TILES_DATA_DIR = os.path.join(DATA_DIR, "tiles")
METADATA_DATA_DIR = os.path.join(DATA_DIR, "metadata")

# Define External Volumes
T7_4TB_DIR = os.path.join('/Volumes', 'T7_4TB')

# Define the TCGA-COAD and TCGA-READ folders
T7_4TB_TCGA_COAD_DIR = os.path.join(T7_4TB_DIR, "TCGA-COAD")
T7_4TB_TCGA_READ_DIR = os.path.join(T7_4TB_DIR, "TCGA-READ")

# Define the Slide Folders
T7_4TB_TCGA_COAD_SLIDE_DIR = os.path.join(T7_4TB_TCGA_COAD_DIR, "Diagnostic+Imaging_Slides")
T7_4TB_TCGA_READ_SLIDE_DIR = os.path.join(T7_4TB_TCGA_READ_DIR,"Diagnostic+Imaging_Slides")

# Define the metadata files
tcga_coad_slide_metadata = os.path.join(T7_4TB_TCGA_COAD_DIR, "TCGA-COAD_metadata_repository_diagnostic+tissue_slides.json")
tcga_read_slide_metadata = os.path.join(T7_4TB_TCGA_READ_DIR, "TCGA-READ_metadata_repository_diagnostic+tissue_slides.json")

