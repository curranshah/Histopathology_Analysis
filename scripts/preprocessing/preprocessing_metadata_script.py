from src.utils import utility_functions
from src.preprocessing import preprocessing_metadata
from directory_config import tcga_coad_rnaseq_metadata


def main():
    """
    Parse TCGA-COAD RNA-seq metadata to build an aliquot-keyed association dictionary and save it
    as a pickled file.
    """
    # association_dict = preprocessing_metadata.parse_slide_metadata_patient_id(tcga_coad_slide_metadata)
    # print(f"Number of patients:{len(association_dict)}")
    # total_slides = 0
    # for patient_id, slides in association_dict.items():
    #     total_slides += len(slides)
    #
    # print(f"Total slides: {total_slides}")
    # association_dict, _ = preprocessing_metadata.parse_slide_metadata_slide_id(tcga_coad_slide_metadata)
    # print(f"Number of slides:{len(association_dict)}")
    #
    # unique_ids = []
    # for slide_id, value in association_dict.items():
    #     patient_id = value['patient_id']
    #     if patient_id not in unique_ids:
    #         unique_ids.append(patient_id)
    # total_patients = len(unique_ids)
    #
    # print(f"Total patients: {total_patients}")

    rnaseq_association_dict, _ = preprocessing_metadata.parse_rnaseq_metadata_submitter_id(tcga_coad_rnaseq_metadata)
    print(f"Number of RNA-seq files: {len(rnaseq_association_dict)}")

    unique_ids = []
    for slide_id, value in rnaseq_association_dict.items():
        patient_id = value['patient_id']
        if patient_id not in unique_ids:
            unique_ids.append(patient_id)
    total_patients = len(unique_ids)

    print(f"Total patients: {total_patients}")

    utility_functions.pickle_metadata_dictionary(rnaseq_association_dict, "tcga_coad_rna-seq_metadata_aliquot_id.pkl")

if __name__ == "__main__":
    main()
