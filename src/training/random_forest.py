import os
import pickle
import numpy as np

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

from src.training.training_data import split_by_patient
from training_config import RESNET50_RANDOM_FOREST_CONFIG


def train_random_forest(extracted_data, save_location=None, batch_size=32, test_size=0.2, val_test_split=0.5, random_state=42):
    """
    Train a Random Forest regressor on image features to predict mechanosensation scores.
    Splits patients into train/validation/test sets, trains the model using hyperparameters from
    RESNET50_RANDOM_FOREST_CONFIG, evaluates on the validation set, and optionally saves the
    model, data splits, training config, and validation results to disk.
    :param extracted_data: Dictionary with 'features', 'mechano_scores', and 'metadata' keys,
    as returned by resnet50_initial_feature_correlation
    :param save_location: Directory to save outputs to. If None outputs are not saved. Default is None
    :param batch_size: Unused parameter reserved for future batched inference. Default is 32
    :param test_size: Fraction of patients to hold out (split into val and test). Default is 0.2
    :param val_test_split: Fraction of the held out patients to use as the test set. Default is 0.5
    :param random_state: Random seed for reproducibility. Default is 42
    :return: Trained RandomForestRegressor model
    """
    features = extracted_data['features']  # Shape: [num_tiles, num_features]
    mechano_scores = np.array(extracted_data['mechano_scores'])  # Shape: [num_tiles]
    metadata = extracted_data['metadata']

    patient_ids = np.array([tile['patient_id'] for tile in metadata])

    # By default, 80% of patients are used for training, 10% for validation, and 10% for testing
    train, val, test = split_by_patient(patient_ids, test_size, val_test_split, random_state)
    X_train, X_val, X_test = features[train], features[val], features[test]
    y_train, y_val, y_test = mechano_scores[train], mechano_scores[val], mechano_scores[test]
    patients_train, patients_val, patients_test = (np.unique(patient_ids[tiles]) for tiles in (train, val, test))

    # Save the splits
    if save_location:
        os.makedirs(save_location, exist_ok=True)



    print(f"Training set: {X_train.shape[0]} tiles from {len(patients_train)} patients")
    print(f"Validation set: {X_val.shape[0]} tiles from {len(patients_val)} patients")
    print(f"Test set: {X_test.shape[0]} tiles from {len(patients_test)} patients")

    # Initialize the random forest model
    rf_model = RandomForestRegressor(
        n_estimators = RESNET50_RANDOM_FOREST_CONFIG['n_estimators'],  # Number of trees
        max_depth = RESNET50_RANDOM_FOREST_CONFIG['max_depth'],  # No limit on depth (trees grow fully)
        min_samples_split = RESNET50_RANDOM_FOREST_CONFIG['min_samples_split'],  # Minimum samples to split a node
        min_samples_leaf = RESNET50_RANDOM_FOREST_CONFIG['min_samples_leaf'],  # Minimum samples in a leaf
        random_state = RESNET50_RANDOM_FOREST_CONFIG['random_state'],
        n_jobs = RESNET50_RANDOM_FOREST_CONFIG['n_jobs'],  # Use all CPU cores
        verbose = RESNET50_RANDOM_FOREST_CONFIG['verbose'] # Show progress
    )

    # Run the random forest training
    print("\nTraining Random Forest...")
    rf_model.fit(X_train, y_train)
    print("Training complete!")

    # Make predictions on validation set
    y_val_pred = rf_model.predict(X_val)

    # Calculate metrics
    val_r2 = r2_score(y_val, y_val_pred)
    val_mse = mean_squared_error(y_val, y_val_pred)
    val_rmse = np.sqrt(val_mse)
    val_mae = mean_absolute_error(y_val, y_val_pred)

    print("\n=== Validation Set Performance ===")
    print(f"R² Score: {val_r2:.4f}")
    print(f"RMSE: {val_rmse:.4f}")
    print(f"MAE: {val_mae:.4f}")

    if save_location:
        os.makedirs(save_location, exist_ok=True)
        model_path = os.path.join(save_location, 'rf_model.pkl')
        with open(model_path, 'wb') as f:
            pickle.dump(rf_model, f)
        print(f"Model saved to {model_path}")
        splits_data = {
            'X_train': X_train,
            'X_val': X_val,
            'X_test': X_test,
            'y_train': y_train,
            'y_val': y_val,
            'y_test': y_test,
            'patients_train': patients_train,
            'patients_val': patients_val,
            'patients_test': patients_test
        }

        splits_path = os.path.join(save_location, 'data_splits.pkl')
        with open(splits_path, 'wb') as f:
            pickle.dump(splits_data, f)

        training_parameter_path = os.path.join(save_location, 'training_config.pkl')
        with open(training_parameter_path, 'wb') as f:
            pickle.dump(RESNET50_RANDOM_FOREST_CONFIG, f)

        validation_data = {
            'val_r2': val_r2,
            'val_mse': val_mse,
            'val_rmse': val_rmse,
            'val_mae': val_mae
        }

        validation_data_path = os.path.join(save_location, 'validation_results.pkl')
        with open(validation_data_path, 'wb') as f:
            pickle.dump(validation_data, f)

    return rf_model
