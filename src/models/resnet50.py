import pickle

import torch
import torchvision.models as models
import torchvision.transforms as transforms
import random
import numpy as np
from PIL import Image
from torchvision.models import ResNet50_Weights
from tqdm import tqdm

from scipy.stats import pearsonr, spearmanr
import matplotlib.pyplot as plt
import src.utils.utility_functions, src.models.GradCAM


# Load pre-trained ResNet50
resnet50 = models.resnet50(pretrained=True)

# Remove the final classification layer to get features
# ResNet50 outputs 2048-dimensional features before the final FC layer
feature_extractor = torch.nn.Sequential(*list(resnet50.children())[:-1])

# Set to evaluation mode
feature_extractor.eval()

# Check if you have GPU available
device = src.utils.utility_functions.specify_device()
feature_extractor = feature_extractor.to(device)

print(f"Using device: {device}")
print(f"Feature extractor ready - outputs 2048-dim features")

# Define preprocessing transforms for 512x512 tiles
preprocess = transforms.Compose([
    transforms.Resize(224),  # Resize from 512 to 224 (what ResNet50 expects)
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],  # ImageNet normalization
                        std=[0.229, 0.224, 0.225])
])


dictionary_path = '../../data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary.pkl'
with open(dictionary_path, 'rb') as f:
    filtered_patient_dictionary_clean = pickle.load(f)

# Test on a single tile
# Get the first patient with tiles
test_patient = list(filtered_patient_dictionary_clean.keys())[0]
test_sample = list(filtered_patient_dictionary_clean[test_patient]['sample_pairs'].keys())[0]
test_slide = list(filtered_patient_dictionary_clean[test_patient]['sample_pairs'][test_sample]['slides'].keys())[0]
test_tile_path = filtered_patient_dictionary_clean[test_patient]['sample_pairs'][test_sample]['slides'][test_slide]['tile_image_path'][0]

print(f"Testing with tile: {test_tile_path}")

# Load and preprocess the image
img = Image.open(test_tile_path).convert('RGB')
img_tensor = preprocess(img).unsqueeze(0).to(device)  # Add batch dimension and move to device

# Extract features
with torch.no_grad():
    features = feature_extractor(img_tensor)
    features = features.squeeze()  # Remove extra dimensions

# print(f"Feature shape: {features.shape}")
# print(f"Feature vector (first 10 values): {features[:10]}")


# Lists to store our results
all_tile_features = []      # Will store 2048-dim feature vectors
all_mechano_scores = []     # Will store the mechano_score for each tile
all_metadata = []           # Will store info about each tile (patient, sample, slide, path)

print("Starting feature extraction...")

# For testing: decide how many patients/slides to process
TESTING_MODE = True
NUM_SLIDES_TO_SAMPLE = 50

if TESTING_MODE:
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

                if len(slides_to_process) >= NUM_SLIDES_TO_SAMPLE:
                    break
            if len(slides_to_process) >= NUM_SLIDES_TO_SAMPLE:
                break
        if len(slides_to_process) >= NUM_SLIDES_TO_SAMPLE:
            break

    print(f"Testing mode: Processing {len(slides_to_process)} slides from sampled patients")
else:
    # Process all slides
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

    print(f"Processing all {len(slides_to_process)} slides")

print("Starting feature extraction...")

# Process each slide with progress bar
# Set batch size
BATCH_SIZE = 32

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
    for i in range(0, len(tile_paths), BATCH_SIZE):
        batch_paths = tile_paths[i:i + BATCH_SIZE]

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

print(f"\nFeature extraction complete!")
print(f"Total tiles processed: {len(all_tile_features)}")


# Convert features list to numpy array
all_tile_features = np.array(all_tile_features)  # Shape: [num_tiles, 2048]

# Create a dictionary to save
extracted_data = {
    'features': all_tile_features,
    'mechano_scores': all_mechano_scores,
    'metadata': all_metadata
}

# Save to pickle
output_path = '../../data/extracted_features/tile_features_resnet50.pkl'
with open(output_path, 'wb') as f:
    pickle.dump(extracted_data, f)

print(f"Features saved to: {output_path}")
print(f"Feature array shape: {all_tile_features.shape}")
print(f"Number of mechano_scores: {len(all_mechano_scores)}")
print(f"Number of metadata entries: {len(all_metadata)}")

# Load the extracted features
features_path = '../../data/extracted_features/tile_features_resnet50.pkl'
with open(features_path, 'rb') as f:
    extracted_data = pickle.load(f)

features = extracted_data['features']  # Shape: [6031, 2048]
mechano_scores = np.array(extracted_data['mechano_scores'])  # Shape: [6031]
metadata = extracted_data['metadata']

print(f"Loaded features shape: {features.shape}")
print(f"Loaded mechano_scores shape: {mechano_scores.shape}")
print(f"Mechano_score range: {mechano_scores.min():.2f} to {mechano_scores.max():.2f}")

# Calculate Pearson correlation between each feature dimension and mechano_scores
correlations = []
p_values = []

print("Calculating correlations for 2048 feature dimensions...")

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

# Let's visualize tiles with high and low mechano_scores
# Find indices of tiles with highest and lowest mechano_scores
highest_mechano_idx = np.argmax(mechano_scores)
lowest_mechano_idx = np.argmin(mechano_scores)

print(f"Highest mechano_score: {mechano_scores[highest_mechano_idx]:.2f}")
print(f"Lowest mechano_score: {mechano_scores[lowest_mechano_idx]:.2f}")

# Get the tile paths
high_tile_path = metadata[highest_mechano_idx]['tile_path']
low_tile_path = metadata[lowest_mechano_idx]['tile_path']

print(f"\nHigh mechano tile: {high_tile_path}")
print(f"Low mechano tile: {low_tile_path}")

# Visualize top correlated feature (Feature 1581 - negative correlation)
print("\n=== Visualizing Feature 1581 (strongest negative correlation) ===")
print("High values in this feature -> LOW mechano_score")

print("\nTile with HIGH mechano_score:")
src.models.GradCAM.visualize_gradcam(high_tile_path, 1581, gradcam, preprocess, device, save_path='../../data/extracted_features/high_mechano_score.png')

print("\nTile with LOW mechano_score:")
src.models.GradCAM.visualize_gradcam(low_tile_path, 1581, gradcam, preprocess, device, save_path='../../data/extracted_features/low_mechano_score.png')