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
    Split tiles into training, validation, and test sets so that all of a patient's tiles stay together.
    Otherwise the model can score well by recognizing patients it has already seen.
    :param patient_ids: Array with the patient_id of every tile
    :param test_size: Fraction of patients to hold out for validation and testing. Default is 0.2
    :param val_test_split: Fraction of the held out patients to use for testing. Default is 0.5
    :param random_state: Random seed for reproducibility. Default is 42
    :return: Arrays of tile indices for the training, validation, and test sets
    """
    holdout_splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train, holdout = next(holdout_splitter.split(patient_ids, groups=patient_ids))

    test_splitter = GroupShuffleSplit(n_splits=1, test_size=val_test_split, random_state=random_state)
    val, test = next(test_splitter.split(holdout, groups=patient_ids[holdout]))
    return train, holdout[val], holdout[test]
