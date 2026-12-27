import numpy as np

from scipy.stats import spearmanr
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error


def evaluate_patients(actual, predicted):
    """
    Compare predicted scores with the actual scores, counting every patient equally.
    :param actual: Series of actual scores, indexed by patient_id
    :param predicted: Series of predicted scores, indexed by patient_id
    :return: Dictionary with the patient-level R², RMSE, MAE, and Spearman correlation
    """
    predicted = predicted.loc[actual.index]
    return {
        'patient_r2': r2_score(actual, predicted),
        'patient_rmse': np.sqrt(mean_squared_error(actual, predicted)),
        'patient_mae': mean_absolute_error(actual, predicted),
        'patient_spearman': spearmanr(actual, predicted)[0]
    }
