import argparse
import json
import os
import pickle

import numpy as np

from src.training.training_data import split_by_patient
from directory_config import COMPILED_PATIENT_DATA_DIR

INPUT_NAME = 'tcga_coad_filtered_primary_tumor_patient_dictionary_log_zscore.pkl'
OUTPUT_NAME = 'tcga_coad_patient_split.json'


def parse_args():
    """
    Read the command line options.
    :return: Namespace with overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Choose the training, validation, and test patients.')
    parser.add_argument('--overwrite', action='store_true',
                        help='Replace the saved split if it already exists. This can change the test patients, so '
                             'models trained with the old split can no longer be compared with new ones')
    return parser.parse_args()


def create_patient_split(patient_dictionary):
    """
    Split the patients that have tiles into 80% training, 10% validation, and 10% testing. Patients
    without tiles are added to training, so that tiling them later doesn't change the other two sets.
    :param patient_dictionary: Filtered patient dictionary
    :return: Dictionary with sorted lists of patient_ids for 'train', 'val', and 'test'
    """
    has_tiles = {patient_id: any(pair['summary']['num_tiles'] > 0 for pair in patient['sample_pairs'].values())
                 for patient_id, patient in patient_dictionary.items()}
    patient_ids = np.array(sorted(patient_id for patient_id in has_tiles if has_tiles[patient_id]))
    without_tiles = [patient_id for patient_id in has_tiles if not has_tiles[patient_id]]

    train, val, test = (patient_ids[patients].tolist() for patients in split_by_patient(patient_ids))
    return {'train': sorted(train + without_tiles), 'val': val, 'test': test}


def main():
    """
    Choose the training, validation, and test patients once and save them, so that every encoder and
    head is trained and evaluated on the same patients.
    """
    args = parse_args()

    output_path = os.path.join(COMPILED_PATIENT_DATA_DIR, OUTPUT_NAME)
    if os.path.exists(output_path) and not args.overwrite:
        raise SystemExit(f"{output_path} already exists. Use --overwrite to replace it.")

    with open(os.path.join(COMPILED_PATIENT_DATA_DIR, INPUT_NAME), 'rb') as f:
        patient_dictionary = pickle.load(f)

    patient_split = create_patient_split(patient_dictionary)
    with open(output_path, 'w') as f:
        json.dump(patient_split, f, indent=2)

    print(', '.join(f"{name}: {len(patients)} patients" for name, patients in patient_split.items()))
    print(f"Saved to {output_path}")


if __name__ == "__main__":
    main()
