import os
import pickle
import numpy as np

from src.training.evaluate import evaluate_patients
from src.training.training_data import average_by_patient, get_split_tiles


def train_head(head, extracted_data, patient_split, save_location=None):
    """
    Train a head to predict mechanosensation scores from image features, evaluate it on the validation
    patients, and optionally save the model, data splits, training config, and validation results to disk.
    The test patients are saved but never scored.
    :param head: Head to train, e.g. RandomForestHead()
    :param extracted_data: Dictionary with 'features', 'mechano_scores', and 'metadata' keys,
    as returned by resnet50_initial_feature_correlation
    :param patient_split: Dictionary with the patient_ids in 'train', 'val', and 'test'
    :param save_location: Directory to save outputs to. If None outputs are not saved. Default is None
    :return: Dictionary of validation results
    """
    features = extracted_data['features']  # Shape: [num_tiles, num_features]
    mechano_scores = np.array(extracted_data['mechano_scores'])  # Shape: [num_tiles]
    patient_ids = np.array([tile['patient_id'] for tile in extracted_data['metadata']])

    tiles = get_split_tiles(patient_ids, patient_split)
    patients = {name: np.unique(patient_ids[tiles[name]]) for name in tiles}
    for name in tiles:
        print(f"{name}: {len(tiles[name])} tiles from {len(patients[name])} patients")

    print(f"\nTraining {type(head).__name__}...")
    train, val = tiles['train'], tiles['val']
    head.fit(features[train], mechano_scores[train], patient_ids[train])
    print("Training complete!")

    results = evaluate_patients(actual=average_by_patient(mechano_scores[val], patient_ids[val]),
                                predicted=head.predict(features[val], patient_ids[val]))

    print("\n=== Validation Set Performance (per patient) ===")
    print(f"R² Score: {results['patient_r2']:.4f}")
    print(f"RMSE: {results['patient_rmse']:.4f}")
    print(f"MAE: {results['patient_mae']:.4f}")
    print(f"Spearman: {results['patient_spearman']:.4f}")

    if save_location:
        os.makedirs(save_location, exist_ok=True)
        head.save(save_location)

        splits_data = {}
        for name in tiles:
            splits_data[f'X_{name}'] = features[tiles[name]]
            splits_data[f'y_{name}'] = mechano_scores[tiles[name]]
            splits_data[f'patients_{name}'] = patients[name]

        outputs = {'data_splits.pkl': splits_data, 'training_config.pkl': head.config, 'validation_results.pkl': results}
        for filename, data in outputs.items():
            with open(os.path.join(save_location, filename), 'wb') as f:
                pickle.dump(data, f)
        print(f"Model and results saved to {save_location}")

    return results
