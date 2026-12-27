"""
Check how strongly hospitals differ in their scores and image features.

    python -m scripts.exploratory.check_hospital_effects --run run_20251101_230746

If the features identify the hospital and hospitals differ in average score, a model can predict the
score without learning anything about mechanosensation.
"""
import argparse
from collections import Counter

import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from scripts.exploratory.evaluation_utils import add_run_argument, load_patient_data, score_predictions

MIN_PATIENTS = 10


def predict_from_hospital(scores, hospitals):
    """
    Predict each patient's score as the average of the other patients at the same hospital. Patients
    who are alone at their hospital get the average of all other patients.
    :return: Predicted scores
    """
    predicted = np.empty(len(scores))
    for i in range(len(scores)):
        others = np.arange(len(scores)) != i
        same_hospital = others & (hospitals == hospitals[i])
        predicted[i] = scores[same_hospital if same_hospital.any() else others].mean()
    return predicted


def main():
    """
    Print hospital sizes and scores, the hospital-only baseline, and how well features identify hospitals.
    """
    parser = argparse.ArgumentParser(description='Check for hospital differences in scores and features.')
    add_run_argument(parser)
    args = parser.parse_args()

    features, scores, hospitals = load_patient_data(args.run)
    counts = Counter(hospitals.tolist())
    print(f"{len(scores)} patients from {len(counts)} hospitals")
    for hospital, count in counts.most_common():
        if count >= MIN_PATIENTS:
            print(f"  {hospital}: {count:3d} patients, average score {scores[hospitals == hospital].mean():.1f}")

    r2, spearman = score_predictions(scores, predict_from_hospital(scores, hospitals))
    print(f"Hospital average only, no images: R2={r2:.3f}  spearman={spearman:.3f}")

    large = np.array([counts[hospital] >= MIN_PATIENTS for hospital in hospitals])
    classifier = make_pipeline(StandardScaler(), SVC(kernel='linear', class_weight='balanced'))
    guessed = cross_val_predict(classifier, features[large], hospitals[large],
                                cv=StratifiedKFold(5, shuffle=True, random_state=0))
    accuracy = balanced_accuracy_score(hospitals[large], guessed)
    print(f"Guessing the hospital from features: balanced accuracy {accuracy:.2f}, "
          f"chance {1 / len(np.unique(hospitals[large])):.2f}")


if __name__ == "__main__":
    main()
