import os

import utility_functions
from src import preprocessing_metadata
from config import T7_4TB_TCGA_COAD_DIR, tcga_coad_slide_metadata

def main():
    # association_dict = preprocessing_metadata.parse_slide_metadata_patient_id(tcga_coad_slide_metadata)
    # print(f"Number of patients:{len(association_dict)}")
    # total_slides = 0
    # for patient_id, slides in association_dict.items():
    #     total_slides += len(slides)
    #
    # print(f"Total slides: {total_slides}")
    association_dict, _ = preprocessing_metadata.parse_slide_metadata_slide_id(tcga_coad_slide_metadata)
    print(f"Number of slides:{len(association_dict)}")

    unique_ids = []
    for slide_id, value in association_dict.items():
        patient_id = value['patient_id']
        if patient_id not in unique_ids:
            unique_ids.append(patient_id)
    total_patients = len(unique_ids)

    print(f"Total patients: {total_patients}")

    # utility_functions.pickle_metadata_dictionary(association_dict, "tcga_coad_slide_metadata_slide_id.pkl")

if __name__ == "__main__":
    main()
