import os
import pickle

import utility_functions
from pathlib import Path
from src.preprocessing import preprocessing_rnaseq, preprocessing_invert_association_dictionary, preprocessing_directory, preprocessing_image
from directory_config import (METADATA_DATA_DIR, T7_4TB_TCGA_COAD_RNASEQ_DIR, T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR,
                              T7_4TB_TCGA_COAD_SLIDE_DIR)

def main():
    """
    Invert a dictionary so that patients are the key value, create paths to the tiled images, and combine slide and gene expression
    information in single dictionary
    :return:
    """
    gene_expression_dictionary_name = "tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl"
    gene_expression_pickled_dictionary = os.path.join(METADATA_DATA_DIR, gene_expression_dictionary_name)
    gene_expression_association_dictionary = utility_functions.load_pickled_association_dictionary(gene_expression_pickled_dictionary)
    gene_expression_patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(association_dictionary=gene_expression_association_dictionary,
                                                                                       data_orign_label='gene_expression_aliquot')

    slide_dictionary_name = "tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl"
    slide_pickled_dictionary = os.path.join(METADATA_DATA_DIR, slide_dictionary_name)
    slide_association_dictionary = utility_functions.load_pickled_association_dictionary(slide_pickled_dictionary)

    slide_patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(association_dictionary=slide_association_dictionary,
                                                                                       data_orign_label='slide')

    # Create paths to directories holding the tiled images
    for patient, all_slides_info in slide_patient_dictionary.items():
        for slide in slide_patient_dictionary[patient]['slide']:
            stem = os.path.join(os.path.join(T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR, patient),slide)
            png_files = [f for f in Path(stem).glob('*.png') if not f.name.startswith('.')]
            slide_patient_dictionary[patient]['slide'][slide]['tile_image_path'] = png_files

    master_patient_dictionary = preprocessing_invert_association_dictionary.create_master_inverted_dictinary(slide_patient_dictionary, gene_expression_patient_dictionary)


    # with open('../data/compiled_patient_data/tcga_coad_master_patient_dictionary.pkl', 'wb') as f:
    #     pickle.dump(master_patient_dictionary, f)


if __name__ == "__main__":
    main()