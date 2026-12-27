import argparse
import os

from src.preprocessing import preprocessing_sample_sheet
from src.utils import utility_functions
from directory_config import tcga_coad_slide_biospec_slide_tsv, tcga_coad_slide_biospec_sample_tsv, METADATA_DATA_DIR

INPUT_NAME = 'tcga_coad_slide_metadata_slide_id.pkl'
OUTPUT_NAME = 'tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl'


def parse_args():
    """
    Read the command line options.
    :return: Namespace with overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Add biospecimen sample sheet data to the slide association dictionary.')
    parser.add_argument('--overwrite', action='store_true',
                        help='Replace the output file if it already exists')
    return parser.parse_args()


def main():
    """
    Add slide-level and sample-level pathology data from the TCGA biospecimen sample sheets
    to the slide association dictionary and save it as a new pickled file.
    """
    args = parse_args()

    output_path = os.path.join(METADATA_DATA_DIR, OUTPUT_NAME)
    if os.path.exists(output_path) and not args.overwrite:
        raise SystemExit(f"{output_path} already exists. Use --overwrite to replace it.")

    association_dict = preprocessing_sample_sheet.load_association_dict(os.path.join(METADATA_DATA_DIR, INPUT_NAME))
    association_dict = preprocessing_sample_sheet.add_slide_sample_sheet_data(association_dict=association_dict, sample_sheet=tcga_coad_slide_biospec_slide_tsv)
    association_dict = preprocessing_sample_sheet.add_sample_sample_sheet_data(association_dict=association_dict, sample_sheet=tcga_coad_slide_biospec_sample_tsv)

    utility_functions.pickle_metadata_dictionary(association_dict, OUTPUT_NAME)
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    main()
