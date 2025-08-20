import os
import pickle
from src import preprocessing_metadata
from config import T7_4TB_TCGA_COAD_DIR, tcga_coad_slide_metadata

def main():
    association_dict = preprocessing_metadata.parse_slide_metadata(tcga_coad_slide_metadata)
    print(f"Number of patients:{len(association_dict)}")

    total_slides = 0
    for patient_id, slides in association_dict.items():
        total_slides += len(slides)

    print(f"Total slides: {total_slides}")

    # preprocessing_metadata.pickle_metadata_dictionary(association_dict, "tcga_coad_slide_metadata.pkl")

if __name__ == "__main__":
    main()
