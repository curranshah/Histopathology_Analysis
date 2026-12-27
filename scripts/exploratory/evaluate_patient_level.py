"""
Test whether average tile features predict the mechanosensation score, with one row per patient.

    python -m scripts.exploratory.evaluate_patient_level --run run_20251101_230746

Runs ridge regression on new patients, new hospitals, and within single hospitals. The shuffled
scores are a sanity check: with no real signal to find, R2 should be about 0.
"""
import argparse

import numpy as np

from scripts.exploratory.evaluation_utils import add_run_argument, load_patient_data, score_predictions

ALPHAS = np.logspace(1, 6, 16)
NUM_FOLDS = 5


def multiply(a, b):
    """
    Matrix product of a and the transpose of b. Uses einsum because the default matrix product gave
    numerical warnings on this data with Apple's math library, which made results hard to trust.
    """
    return np.einsum('ij,kj->ik', a, b, optimize=False)


def ridge_predict(train_features, train_scores, test_features):
    """
    Fit ridge regression and predict the test rows. Scaling and the choice of alpha (by leave-one-out
    error) use only the training rows, so nothing leaks from the test set.
    :return: Predicted scores for test_features
    """
    mean, std = train_features.mean(axis=0), train_features.std(axis=0)
    std[std == 0] = 1
    train = (train_features - mean) / std
    test = (test_features - mean) / std
    score_mean = train_scores.mean()

    eigenvalues, eigenvectors = np.linalg.eigh(multiply(train, train))
    eigenvalues = np.clip(eigenvalues, 0, None)
    projected = np.einsum('ij,i->j', eigenvectors, train_scores - score_mean)

    best_error, best_weights = np.inf, None
    for alpha in ALPHAS:
        weights = np.einsum('ij,j->i', eigenvectors, projected / (eigenvalues + alpha))
        diagonal = np.einsum('ij,j->i', eigenvectors ** 2, 1 / (eigenvalues + alpha))
        error = ((weights / diagonal) ** 2).mean()  # leave-one-out error, without refitting
        if error < best_error:
            best_error, best_weights = error, weights

    predicted = np.einsum('ij,j->i', multiply(test, train), best_weights) + score_mean
    if not np.isfinite(predicted).all():
        raise ValueError('Ridge regression gave non-finite predictions')
    return predicted


def random_folds(count, seed):
    """
    Assign count items to folds at random, with folds as equal in size as possible.
    """
    folds = np.arange(count) % NUM_FOLDS
    np.random.default_rng(seed).shuffle(folds)
    return folds


def hospital_folds(hospitals, seed):
    """
    Assign whole hospitals to folds at random, so test patients always come from new hospitals.
    """
    names = np.unique(hospitals)
    fold_by_hospital = dict(zip(names, random_folds(len(names), seed)))
    return np.array([fold_by_hospital[hospital] for hospital in hospitals])


def evaluate(name, features, scores, fold_sets):
    """
    Cross-validate once per set of folds and print the average score and its range.
    """
    results = []
    for folds in fold_sets:
        predicted = np.empty(len(scores))
        for fold in np.unique(folds):
            test = folds == fold
            predicted[test] = ridge_predict(features[~test], scores[~test], features[test])
        results.append(score_predictions(scores, predicted))
    r2, spearman = np.array(results).T
    print(f"{name:18s} n={len(scores):3d}  R2={r2.mean():6.3f} [{r2.min():.3f}, {r2.max():.3f}]  "
          f"spearman={spearman.mean():6.3f}", flush=True)


def main():
    """
    Run the patient-level tests and print the results.
    """
    parser = argparse.ArgumentParser(description='Evaluate patient-averaged features with ridge regression.')
    add_run_argument(parser)
    parser.add_argument('--hospitals', nargs='+', default=['AA', 'A6'],
                        help='Hospital codes to test on their own. Default is the two largest, AA and A6')
    args = parser.parse_args()

    features, scores, hospitals = load_patient_data(args.run)
    count = len(scores)
    evaluate('New patients', features, scores, [random_folds(count, seed) for seed in range(10)])
    evaluate('New hospitals', features, scores, [hospital_folds(hospitals, seed) for seed in range(10)])
    evaluate('Shuffled scores', features, np.random.default_rng(1).permutation(scores),
             [random_folds(count, seed) for seed in range(5)])
    for hospital in args.hospitals:
        rows = hospitals == hospital
        if rows.sum() < 2 * NUM_FOLDS:
            print(f"Only {hospital}: skipped, too few patients ({rows.sum()})")
            continue
        evaluate(f'Only hospital {hospital}', features[rows], scores[rows],
                 [random_folds(rows.sum(), seed) for seed in range(10)])


if __name__ == "__main__":
    main()
