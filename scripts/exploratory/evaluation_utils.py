import os

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import r2_score

from src.utils import utility_functions
from directory_config import RESNET50_EXPERIMENTS_DIR


def add_run_argument(parser):
    """
    Add the --run option shared by the scripts that read saved ResNet50 features.
    :param parser: argparse.ArgumentParser to add the option to
    """
    parser.add_argument('--run', required=True,
                        help='Run folder name in experiments/resnet50, e.g. run_20251101_230746')


def get_hospital_code(patient_id):
    """
    Get the TCGA tissue source site from a patient_id, e.g. 'AA' from TCGA-AA-3672.
    :param patient_id: TCGA patient_id
    :return: Two character hospital code
    """
    return patient_id.split('-')[1]


def load_tile_data(run):
    """
    Load the saved tile features from a run folder.
    :param run: Run folder name in experiments/resnet50
    :return: features [num_tiles, 2048], mechano_scores, patient_ids, and hospitals (one entry per tile)
    """
    path = os.path.join(RESNET50_EXPERIMENTS_DIR, run, 'extracted_features.pkl')
    if not os.path.exists(path):
        raise SystemExit(f"{path} not found. Check --run.")

    data = utility_functions.load_pickled_association_dictionary(path)
    features = np.asarray(data['features'], dtype=np.float32)
    mechano_scores = np.array(data['mechano_scores'], dtype=float)
    patient_ids = np.array([tile['patient_id'] for tile in data['metadata']])
    hospitals = np.array([get_hospital_code(patient_id) for patient_id in patient_ids])
    return features, mechano_scores, patient_ids, hospitals


def load_patient_data(run):
    """
    Average the tile features and scores for each patient, so that every patient counts once.
    :param run: Run folder name in experiments/resnet50
    :return: features [num_patients, 2048], mechano_scores, and hospitals (one entry per patient)
    """
    tile_features, tile_scores, tile_patient_ids, _ = load_tile_data(run)
    patient_ids, patient_index = np.unique(tile_patient_ids, return_inverse=True)

    features = np.stack([tile_features[patient_index == i].astype(np.float64).mean(axis=0)
                         for i in range(len(patient_ids))])
    mechano_scores = np.bincount(patient_index, tile_scores) / np.bincount(patient_index)
    hospitals = np.array([get_hospital_code(patient_id) for patient_id in patient_ids])
    return features, mechano_scores, hospitals


def score_predictions(actual, predicted):
    """
    Score predictions against the actual values.
    :return: Tuple of (R2, Spearman correlation)
    """
    return r2_score(actual, predicted), spearmanr(actual, predicted)[0]
