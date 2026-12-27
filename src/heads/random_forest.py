import os
import pickle

from sklearn.ensemble import RandomForestRegressor

from src.training.training_data import average_by_patient
from training_config import RESNET50_RANDOM_FOREST_CONFIG


class RandomForestHead:
    """
    Predicts a score for every tile with a Random Forest, then averages each patient's tiles.
    Every head has the same fit, predict, and save functions so that they can be trained and compared the same way.
    """

    def __init__(self, config=RESNET50_RANDOM_FOREST_CONFIG):
        """
        :param config: Dictionary of RandomForestRegressor settings. Default is RESNET50_RANDOM_FOREST_CONFIG
        """
        self.config = config
        self.model = RandomForestRegressor(**config)

    def fit(self, features, mechano_scores, patient_ids):
        """
        Train on individual tiles, where every tile has the score of the sample it came from.
        :param features: Array of tile features [num_tiles, num_features]
        :param mechano_scores: Array with the score of every tile
        :param patient_ids: Array with the patient_id of every tile. Not used by this head
        """
        self.model.fit(features, mechano_scores)

    def predict(self, features, patient_ids):
        """
        Predict one score per patient.
        :param features: Array of tile features [num_tiles, num_features]
        :param patient_ids: Array with the patient_id of every tile
        :return: Series of predicted scores, indexed by patient_id
        """
        return average_by_patient(self.model.predict(features), patient_ids)

    def save(self, save_location):
        """
        Save the trained forest.
        :param save_location: Directory to save the model in
        """
        with open(os.path.join(save_location, 'rf_model.pkl'), 'wb') as f:
            pickle.dump(self.model, f)
