"""
Compare the same Random Forest on the same tiles while changing only how the tiles are split.

    python -m scripts.exploratory.compare_tile_splits --run run_20251101_230746

A drop from 'tiles' to 'patients' means the model was recognizing patients. A further drop to
'hospitals' means it was also relying on differences between hospitals.
"""
import argparse

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold, KFold

from scripts.exploratory.evaluation_utils import add_run_argument, load_tile_data, score_predictions
from training_config import RESNET50_RANDOM_FOREST_CONFIG

# A lighter forest on fewer tiles keeps this quick. Compare these scores with each other, not with
# the validation R2 saved by the full training run
TILES_PER_PATIENT = 25
FOREST_CONFIG = {**RESNET50_RANDOM_FOREST_CONFIG, 'max_features': 0.1, 'verbose': 0}


def parse_args():
    """
    Read the command line options.
    :return: Namespace with run (str), splits (list), and jobs (int)
    """
    parser = argparse.ArgumentParser(description='Compare tile, patient and hospital level splits.')
    add_run_argument(parser)
    parser.add_argument('--splits', nargs='+', choices=['tiles', 'patients', 'hospitals'],
                        default=['tiles', 'patients', 'hospitals'], help='Splits to compare. Default is all three')
    parser.add_argument('--jobs', type=int, default=6, help='CPU cores to use. Default is 6')
    return parser.parse_args()


def sample_tiles(patient_ids, tiles_per_patient, seed=0):
    """
    Pick up to tiles_per_patient random tiles from every patient.
    :return: Sorted array of tile indices
    """
    rng = np.random.default_rng(seed)
    return np.sort(np.concatenate([rng.permutation(np.where(patient_ids == patient_id)[0])[:tiles_per_patient]
                                   for patient_id in np.unique(patient_ids)]))


def main():
    """
    Cross-validate the forest under each requested split and print the scores.
    """
    args = parse_args()
    features, scores, patient_ids, hospitals = load_tile_data(args.run)
    keep = sample_tiles(patient_ids, TILES_PER_PATIENT)
    features, scores, patient_ids, hospitals = features[keep], scores[keep], patient_ids[keep], hospitals[keep]
    print(f"Using {len(keep)} tiles from {len(np.unique(patient_ids))} patients")

    splitters = {
        'tiles': (KFold(5, shuffle=True, random_state=0), None),
        'patients': (GroupKFold(5), patient_ids),
        'hospitals': (GroupKFold(5), hospitals)
    }
    for name in args.splits:
        splitter, groups = splitters[name]
        predicted = np.empty(len(scores))
        for train, test in splitter.split(features, scores, groups):
            forest = RandomForestRegressor(**{**FOREST_CONFIG, 'n_jobs': args.jobs})
            predicted[test] = forest.fit(features[train], scores[train]).predict(features[test])
        r2, spearman = score_predictions(scores, predicted)
        print(f"Split by {name:10s} R2={r2:6.3f}  spearman={spearman:6.3f}", flush=True)


if __name__ == "__main__":
    main()
