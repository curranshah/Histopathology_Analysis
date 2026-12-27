import numpy as np
import pandas as pd

from sklearn.model_selection import GroupShuffleSplit


def update_mechano_scores(extracted_data, patient_dictionary):
    """
    Replace the scores saved with the extracted features by looking up each tile's sample in the patient
    dictionary. This allows a new scoring method to be used without extracting the features again.
    :param extracted_data: Dictionary with 'features', 'mechano_scores', and 'metadata' keys,
    as returned by resnet50_initial_feature_correlation
    :param patient_dictionary: Filtered patient dictionary containing the scores to use
    :return: Copy of extracted_data with the updated mechano_scores
    """
    sample_scores = {sample_id: pair['summary']['avg_mechano_score']
                     for patient in patient_dictionary.values()
                     for sample_id, pair in patient['sample_pairs'].items()}

    sample_ids = [tile['sample_id'] for tile in extracted_data['metadata']]
    missing = sorted({sample_id for sample_id in sample_ids if sample_scores.get(sample_id) is None})
    if missing:
        raise ValueError(f"No mechano_score for {len(missing)} samples, including {missing[:5]}")

    return {**extracted_data, 'mechano_scores': [sample_scores[sample_id] for sample_id in sample_ids]}


def split_by_patient(patient_ids, test_size=0.2, val_test_split=0.5, random_state=42):
    """
    Split patients into training, validation, and test sets. Repeated patients always stay together.
    :param patient_ids: Array of patient_ids
    :param test_size: Fraction of patients to hold out for validation and testing. Default is 0.2
    :param val_test_split: Fraction of the held out patients to use for testing. Default is 0.5
    :param random_state: Random seed for reproducibility. Default is 42
    :return: Arrays of indices into patient_ids for the training, validation, and test sets
    """
    holdout_splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train, holdout = next(holdout_splitter.split(patient_ids, groups=patient_ids))

    test_splitter = GroupShuffleSplit(n_splits=1, test_size=val_test_split, random_state=random_state)
    val, test = next(test_splitter.split(holdout, groups=patient_ids[holdout]))
    return train, holdout[val], holdout[test]


def get_split_tiles(patient_ids, patient_split):
    """
    Find the tiles in each set, so that all of a patient's tiles stay together. Otherwise the model can
    score well by recognizing patients it has already seen.
    :param patient_ids: Array with the patient_id of every tile
    :param patient_split: Dictionary with the patient_ids in 'train', 'val', and 'test'
    :return: Dictionary with an array of tile indices for 'train', 'val', and 'test'
    """
    missing = sorted(set(patient_ids) - {patient_id for patients in patient_split.values() for patient_id in patients})
    if missing:
        raise ValueError(f"{len(missing)} patients are not in the saved split, including {missing[:5]}")

    return {name: np.flatnonzero(np.isin(patient_ids, patients)) for name, patients in patient_split.items()}


def average_by_patient(values, patient_ids):
    """
    Average tile values so that there is one per patient.
    :param values: Array with one value per tile
    :param patient_ids: Array with the patient_id of every tile
    :return: Series of averages, indexed by patient_id
    """
    return pd.Series(values).groupby(patient_ids).mean()
