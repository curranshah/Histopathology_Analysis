import os
import utility_functions
from src.preprocessing import preprocessing_rnaseq, preprocessing_invert_association_dictionary, preprocessing_directory, preprocessing_image
from directory_config import METADATA_DATA_DIR, T7_4TB_TCGA_COAD_RNASEQ_DIR, T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR, T7_4TB_TCGA_COAD_SLIDE_DIR

def main():
    # dictionary_name = "tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl"
    dictionary_name = "tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl"
    pickled_dictionary = os.path.join(METADATA_DATA_DIR, dictionary_name)
    association_dictionary = utility_functions.load_pickled_association_dictionary(pickled_dictionary)

    # patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(association_dictionary=association_dictionary,
    #                                                                                    data_orign_label='gene_expression_aliquot')


    patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(association_dictionary=association_dictionary,
                                                                                       data_orign_label='slide')




    # for patient, all_slides_info in patient_dictionary.items():
    #     for slide in patient_dictionary[patient]['slide']:
    #         print(patient_dictionary[patient]['slide'][slide]['filename'])




if __name__ == "__main__":
    main()