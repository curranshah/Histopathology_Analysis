import argparse
import os

from src.utils import utility_functions
from src.preprocessing import preprocessing_metadata
from directory_config import METADATA_DATA_DIR, tcga_coad_rnaseq_metadata, tcga_coad_slide_metadata

# What differs between the two modes: how to parse, what to read, and what to save as
METADATA_TYPES = {
    'slide': {
        'parser': preprocessing_metadata.parse_slide_metadata_slide_id,
        'input': tcga_coad_slide_metadata,
        'output': 'tcga_coad_slide_metadata_slide_id.pkl'
    },
    'rnaseq': {
        'parser': preprocessing_metadata.parse_rnaseq_metadata_submitter_id,
        'input': tcga_coad_rnaseq_metadata,
        'output': 'tcga_coad_rna-seq_metadata_aliquot_id.pkl'
    }
}


def parse_args():
    """
    Read the command line options.
    :return: Namespace with type ('slide' or 'rnaseq') and overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Build an association dictionary from TCGA-COAD metadata.')
    parser.add_argument('--type', choices=list(METADATA_TYPES), required=True,
                        help='Which metadata to parse')
    parser.add_argument('--overwrite', action='store_true',
                        help='Replace the output file if it already exists')
    return parser.parse_args()


def main():
    """
    Parse TCGA-COAD slide or RNA-seq metadata into an association dictionary (keyed by slide or
    aliquot) and save it as a pickled file.
    """
    args = parse_args()
    config = METADATA_TYPES[args.type]

    output_path = os.path.join(METADATA_DATA_DIR, config['output'])
    if os.path.exists(output_path) and not args.overwrite:
        raise SystemExit(f"{output_path} already exists. Use --overwrite to replace it.")

    association_dict, repeated_ids = config['parser'](config['input'])
    patient_ids = {info['patient_id'] for info in association_dict.values()}

    print(f"Number of {args.type} entries: {len(association_dict)}")
    print(f"Total patients: {len(patient_ids)}")
    print(f"Repeated IDs skipped: {len(repeated_ids)}")

    utility_functions.pickle_metadata_dictionary(association_dict, config['output'])
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    main()
