import pickle

import torch
import torchvision.models as models
import torchvision.transforms as transforms
import random
import numpy as np
import datetime
import os
from PIL import Image
from torchvision.models import ResNet50_Weights
from tqdm import tqdm
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
import matplotlib.pyplot as plt


from scipy.stats import pearsonr, spearmanr
from directory_config import RESNET50_EXPERIMENTS_DIR
from training_config import RESNET50_RANDOM_FOREST_CONFIG
import src.utils.utility_functions, src.models.GradCAM


def resnet50_initial_feature_correlation(filtered_patient_dictionary_clean, save_location=None, batch_size=32, testing_mode=False,
                                         sample_slides=50):
    """
    Use ResNet50 to correlate image features with mechanosensitive gene expression
    :param filtered_patient_dictionary_clean: Dictionary containing patient slide information and gene expression
    information while excluding any patients that are missing either slide or gene expression information
    :param save_location: Directory information for where to save the results, if none the code will create a directory.  Default is None
    :param batch_size: Batch size to process tiles in.  Default is 32
    :param testing_mode: Boolean statement to run the function on abbreviated number of slides.  Default is False
    :param sample_slides: Number of slides to run when testing_mode is True.  Default is 50

    :return: extracted_data dictionary, save_location directory information
    """
    resnet50 = models.resnet50(pretrained=True)
    # Remove the final classification layer to get features
    # ResNet50 outputs 2048-dimensional features before the final FC layer
    feature_extractor = torch.nn.Sequential(*list(resnet50.children())[:-1])

    # Set to evaluation mode
    feature_extractor.eval()

    # Check if you have GPU available
    device = src.utils.utility_functions.specify_device()
    feature_extractor = feature_extractor.to(device)

    # Define preprocessing transforms for 512x512 tiles
    preprocess = transforms.Compose([
        transforms.Resize(224),  # Resize from 512 to 224 (what ResNet50 expects)
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],  # ImageNet normalization
                             std=[0.229, 0.224, 0.225])
    ])

    # Lists to store results
    all_tile_features = []  # Will store 2048-dim feature vectors
    all_mechano_scores = []  # Will store the mechano_score for each tile
    all_metadata = []  # Will store info about each tile (patient, sample, slide, path)

    if testing_mode:
        # Randomly sample patients and collect slides until we have ~50 slides
        all_patient_ids = list(filtered_patient_dictionary_clean.keys())
        random.shuffle(all_patient_ids)

        slides_to_process = []
        for patient_id in all_patient_ids:
            patient_data = filtered_patient_dictionary_clean[patient_id]
            for sample_id, sample_data in patient_data['sample_pairs'].items():
                for slide_id, slide_info in sample_data['slides'].items():
                    mechano_score = sample_data['summary']['avg_mechano_score']
                    slides_to_process.append({
                        'patient_id': patient_id,
                        'sample_id': sample_id,
                        'slide_id': slide_id,
                        'slide_info': slide_info,
                        'mechano_score': mechano_score
                    })

                    if len(slides_to_process) >= sample_slides:
                        break
                if len(slides_to_process) >= sample_slides:
                    break
            if len(slides_to_process) >= sample_slides:
                break
    else:
        slides_to_process = []
        for patient_id, patient_data in filtered_patient_dictionary_clean.items():
            for sample_id, sample_data in patient_data['sample_pairs'].items():
                for slide_id, slide_info in sample_data['slides'].items():
                    mechano_score = sample_data['summary']['avg_mechano_score']
                    slides_to_process.append({
                        'patient_id': patient_id,
                        'sample_id': sample_id,
                        'slide_id': slide_id,
                        'slide_info': slide_info,
                        'mechano_score': mechano_score
                    })

    print(f"{'Testing mode' if testing_mode else 'Full mode'}: Processing {len(slides_to_process)} slides")
    # Process each slide with progress bar
    for slide_data in tqdm(slides_to_process, desc="Extracting features"):
        patient_id = slide_data['patient_id']
        sample_id = slide_data['sample_id']
        slide_id = slide_data['slide_id']
        slide_info = slide_data['slide_info']
        mechano_score = slide_data['mechano_score']

        # Get all tile paths for this slide
        tile_paths = slide_info['tile_image_path']

        # Process tiles in batches
        for i in range(0, len(tile_paths), batch_size):
            batch_paths = tile_paths[i:i + batch_size]

            # Load and preprocess batch of tiles
            batch_images = []
            for tile_path in batch_paths:
                img = Image.open(tile_path).convert('RGB')
                img_tensor = preprocess(img)
                batch_images.append(img_tensor)

            # Stack into batch tensor: [batch_size, 3, 224, 224]
            batch_tensor = torch.stack(batch_images).to(device)

            # Extract features for entire batch
            with torch.no_grad():
                batch_features = feature_extractor(batch_tensor)
                batch_features = batch_features.view(batch_features.size(0), -1)

            # Store results for each tile in the batch
            for j, tile_path in enumerate(batch_paths):
                all_tile_features.append(batch_features[j].cpu().numpy())
                all_mechano_scores.append(mechano_score)
                all_metadata.append({
                    'patient_id': patient_id,
                    'sample_id': sample_id,
                    'slide_id': slide_id,
                    'tile_path': str(tile_path)
                })
    # Convert features list to numpy array
    all_tile_features = np.array(all_tile_features)  # Shape: [num_tiles, 2048]

    # Create a dictionary to save
    extracted_data = {
        'features': all_tile_features,
        'mechano_scores': all_mechano_scores,
        'metadata': all_metadata
    }

    # Create the name for save_location with timestamp if not provided
    if save_location is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        save_location = os.path.join(RESNET50_EXPERIMENTS_DIR, f"run_{timestamp}")

    # Create save directory at location if it doesn't exist
    os.makedirs(save_location, exist_ok=True)
    save_file = os.path.join(save_location, 'extracted_features.pkl')

    with open(save_file, 'wb') as f:
        pickle.dump(extracted_data, f)

    return extracted_data, save_location

def resnet50_gradcam_analysis(extracted_data, save_location, overlay_images=3, top_dim=3):
    """
    Visualize the results of the resnet50 feature correlation with mechanosensitivity using GradCAM.

    :param extracted_data: Dictionary containing the features, mechano_scores, and metadata.  Expecting output of resnet50_feature_correlation
    :param save_location: Directory information to save overlayed images
    :param overlay_images: Number of overlayed images to save.  Default is 3
    :param top_dim: Number of dimension features to overaly on slide.  Default is 3

    :return: None
    """
    device = src.utils.utility_functions.specify_device()
    preprocess = transforms.Compose([
            transforms.Resize(224),  # Resize from 512 to 224 (what ResNet50 expects)
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],  # ImageNet normalization
                                std=[0.229, 0.224, 0.225])
        ])
    features = extracted_data['features']  # Shape: [6031, 2048]
    mechano_scores = np.array(extracted_data['mechano_scores'])  # Shape: [6031]
    metadata = extracted_data['metadata']

    print(f"Loaded features shape: {features.shape}")
    print(f"Loaded mechano_scores shape: {mechano_scores.shape}")
    print(f"Mechano_score range: {mechano_scores.min():.2f} to {mechano_scores.max():.2f}")

    # Calculate Pearson correlation between each feature dimension and mechano_scores
    correlations = []
    p_values = []

    for i in range(features.shape[1]):  # Loop through all 2048 dimensions
        feature_dim = features[:, i]  # Get all tiles' values for dimension i

        # Calculate Pearson correlation
        corr, p_val = pearsonr(feature_dim, mechano_scores)

        correlations.append(corr)
        p_values.append(p_val)

    # Convert to numpy arrays
    correlations = np.array(correlations)
    p_values = np.array(p_values)

    print(f"\nCorrelation analysis complete!")
    print(f"Correlation range: {correlations.min():.4f} to {correlations.max():.4f}")
    print(f"Mean absolute correlation: {np.abs(correlations).mean():.4f}")



    # Find top positively and negatively correlated features
    top_n = 10

    # Sort by correlation value
    sorted_indices = np.argsort(np.abs(correlations))[::-1]  # Descending order by absolute value

    print(f"\nTop {top_n} features by absolute correlation:")
    print("Rank | Feature Dim | Correlation | P-value")
    print("-" * 50)
    for rank, idx in enumerate(sorted_indices[:top_n], 1):
        print(f"{rank:4d} | {idx:11d} | {correlations[idx]:11.4f} | {p_values[idx]:.2e}")

    # Separate top positive and negative
    top_positive_idx = np.argsort(correlations)[::-1][:top_n]
    top_negative_idx = np.argsort(correlations)[:top_n]

    # After calculating correlations, before Grad-CAM
    correlation_results = {
        'correlations': correlations,
        'p_values': p_values,
        'top_positive_idx': top_positive_idx,
        'top_negative_idx': top_negative_idx
    }
    with open(os.path.join(save_location, 'correlation_results.pkl'), 'wb') as f:
        pickle.dump(correlation_results, f)

    print(f"\nTop {top_n} POSITIVE correlations (high feature → high mechano_score):")
    for rank, idx in enumerate(top_positive_idx, 1):
        print(f"{rank:4d} | Dim {idx:4d} | r={correlations[idx]:6.4f} | p={p_values[idx]:.2e}")

    print(f"\nTop {top_n} NEGATIVE correlations (high feature → low mechano_score):")
    for rank, idx in enumerate(top_negative_idx, 1):
        print(f"{rank:4d} | Dim {idx:4d} | r={correlations[idx]:6.4f} | p={p_values[idx]:.2e}")

    # We need to reconstruct the feature extractor slightly differently for Grad-CAM
    # because we need access to intermediate layers

    # Load ResNet50 again
    resnet50_gradcam = models.resnet50(weights=ResNet50_Weights.IMAGENET1K_V1)
    resnet50_gradcam.eval()
    resnet50_gradcam = resnet50_gradcam.to(device)

    # The last convolutional layer in ResNet50 is layer4
    target_layer = resnet50_gradcam.layer4[-1].conv3  # Last conv layer before pooling

    # Create Grad-CAM object
    gradcam = src.models.GradCAM.GradCAM(resnet50_gradcam, target_layer)

    print("Grad-CAM initialized!")
    print(f"Target layer: {target_layer}")

    high_mechano_indices = np.argsort(mechano_scores)[::-1]  # HIGHEST to LOWEST
    low_mechano_indices = np.argsort(mechano_scores)  # LOWEST to HIGHEST

    for x in range(overlay_images):
        # Save 3 highest mechanosensation score images with top_dim ResNet50 dimensions
        for rank, idx in enumerate(top_positive_idx[:top_dim], 1):
                high_mechano_idx = high_mechano_indices[x]
                high_tile_path = metadata[high_mechano_idx]['tile_path']
                src.models.GradCAM.visualize_gradcam(high_tile_path,
                                                     feature_dim=idx,
                                                     gradcam=gradcam,
                                                     preprocess=preprocess,
                                                     device=device,
                                                     save_path=f'{save_location}/high_mechano_img_{x}_rank_{rank}_feature_dim_{idx}.png')

        for rank, idx in enumerate(top_negative_idx[:top_dim], 1):
            # Save 3 lowest mechanosensation score images with top_dim ResNet50 dimensions
                low_mechano_idx = low_mechano_indices[x]
                low_tile_path = metadata[low_mechano_idx]['tile_path']
                src.models.GradCAM.visualize_gradcam(low_tile_path,
                                                     feature_dim=idx,
                                                     gradcam=gradcam,
                                                     preprocess=preprocess,
                                                     device=device,
                                                     save_path=f'{save_location}/low_mechano_img_{x}_rank_{rank}_feature_dim_{idx}.png')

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

def resnet50_random_forest_correlation(extracted_data, save_location=None, batch_size=32, test_size=0.2, val_test_split=0.5, random_state=42):
    """
    Train a Random Forest regressor on ResNet50 features to predict mechanosensation scores.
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
    features = extracted_data['features']  # Shape: [num_tiles, 2048]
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