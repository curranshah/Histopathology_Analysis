import os
from src.utils import utility_functions
from directory_config import METADATA_DATA_DIR


def main():
    """
    Load a pickled association dictionary and print all key-value pairs. Useful for inspecting
    dictionary contents during development.
    """
    dictionary_name = "tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl"
    # dictionary_name = "tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl"
    # dictionary_name = "tcga_coad_slide_metadata_slide_id_sample_sheet.pkl"
    pickled_dictionary = os.path.join(METADATA_DATA_DIR, dictionary_name)
    dictionary = utility_functions.load_pickled_association_dictionary(pickled_dictionary)

    for key, value in dictionary.items():
        print(f"key is: {key}")
        print(f"value is: {value}")

if __name__ == "__main__":
    main()