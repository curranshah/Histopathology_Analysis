import argparse
import os

from src.utils import utility_functions
from src.preprocessing import preprocessing_rnaseq
from directory_config import METADATA_DATA_DIR, T7_4TB_TCGA_COAD_RNASEQ_DIR

INPUT_NAME = 'tcga_coad_rna-seq_metadata_aliquot_id.pkl'
OUTPUT_NAME = 'tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl'


def parse_args():
    """
    Read the command line options.
    :return: Namespace with overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Add gene expression data and mechanosensation scores to the aliquot dictionary.')
    parser.add_argument('--overwrite', action='store_true',
                        help='Replace the output file if it already exists')
    return parser.parse_args()


def main():
    """
    Add RNA-seq gene expression data and mechanosensation scores to the aliquot association
    dictionary and save the updated dictionary as a new pickled file.
    """
    args = parse_args()

    output_path = os.path.join(METADATA_DATA_DIR, OUTPUT_NAME)
    if os.path.exists(output_path) and not args.overwrite:
        raise SystemExit(f"{output_path} already exists. Use --overwrite to replace it.")

    pickled_dictionary = os.path.join(METADATA_DATA_DIR, INPUT_NAME)
    rnaseq_association_dictionary = utility_functions.load_pickled_association_dictionary(pickled_dictionary)
    rnaseq_association_dictionary, _ = preprocessing_rnaseq.add_rnaseq_data(rnaseq_association_dictionary, T7_4TB_TCGA_COAD_RNASEQ_DIR)

    utility_functions.pickle_metadata_dictionary(rnaseq_association_dictionary, OUTPUT_NAME)
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    main()
