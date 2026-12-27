import argparse
import json
import os
import pickle

from src.heads.random_forest import RandomForestHead
from src.encoders.resnet50 import resnet50_initial_feature_correlation, resnet50_gradcam_analysis
from src.training.train_head import train_head
from src.training.training_data import update_mechano_scores
from directory_config import COMPILED_PATIENT_DATA_DIR, RESNET50_EXPERIMENTS_DIR, T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR

DICTIONARY_NAME = 'tcga_coad_filtered_primary_tumor_patient_dictionary_log_zscore.pkl'
PATIENT_SPLIT_NAME = 'tcga_coad_patient_split.json'
FEATURES_NAME = 'extracted_features.pkl'

# The files each stage writes to the run folder, used to avoid replacing earlier results by accident
STAGE_OUTPUTS = {
    'extract': [FEATURES_NAME],
    'gradcam': ['correlation_results.pkl'],
    'train': ['rf_model.pkl', 'data_splits.pkl', 'training_config.pkl', 'validation_results.pkl']
}


def parse_args():
    """
    Read the command line options.
    :return: Namespace with stages (list), run (str or None), output_run (str or None), and overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Run stages of the ResNet50 + Random Forest pipeline.')
    parser.add_argument('--stages', nargs='+', choices=list(STAGE_OUTPUTS), required=True,
                        help='Stages to run. They always run in the order extract, gradcam, train')
    parser.add_argument('--run',
                        help='Run folder name in experiments/resnet50, e.g. run_20251101_230746. '
                             'Required unless extracting, which creates a new timestamped folder by default')
    parser.add_argument('--output-run',
                        help='Run folder name to save gradcam and train results in. Default is the same folder as '
                             '--run. Cannot be used with the extract stage')
    parser.add_argument('--overwrite', action='store_true',
                        help="Replace a stage's results if they already exist in the run folder")
    args = parser.parse_args()

    if args.run is None and 'extract' not in args.stages:
        parser.error('--run is required unless --stages includes extract')
    if args.output_run and 'extract' in args.stages:
        parser.error('--output-run cannot be used with the extract stage')
    return args


def check_before_running(stages, features_location, save_location, overwrite):
    """
    Stop early if results would be replaced or inputs are missing, before any slow work starts.
    :param stages: List of stages to run
    :param features_location: Path to the run folder with the saved features, or None if they will be extracted
    :param save_location: Path to the run folder to save results in, or None if a new one will be created
    :param overwrite: Whether existing results may be replaced
    """
    if save_location and not overwrite:
        existing = [name for stage in STAGE_OUTPUTS if stage in stages for name in STAGE_OUTPUTS[stage]
                    if os.path.exists(os.path.join(save_location, name))]
        if existing:
            raise SystemExit(f"{save_location} already has: {', '.join(existing)}. Use --output-run "
                             f"to save elsewhere, or --overwrite to replace.")

    if 'extract' not in stages and not os.path.exists(os.path.join(features_location, FEATURES_NAME)):
        raise SystemExit(f"No {FEATURES_NAME} in {features_location}. Check --run, or run the extract stage first.")

    # Extraction and GradCAM both open the tile images. Training only needs the saved features
    if ('extract' in stages or 'gradcam' in stages) and not os.path.isdir(T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR):
        raise SystemExit(f"Tile folder not found: {T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR}. Is the T7 drive plugged in?")

    if not os.path.exists(os.path.join(COMPILED_PATIENT_DATA_DIR, DICTIONARY_NAME)):
        raise SystemExit(f"{DICTIONARY_NAME} not found. Run filtering_patient_dictionary_script.py first.")

    if 'train' in stages and not os.path.exists(os.path.join(COMPILED_PATIENT_DATA_DIR, PATIENT_SPLIT_NAME)):
        raise SystemExit(f"{PATIENT_SPLIT_NAME} not found. Run create_patient_split_script.py first.")


def main():
    """
    Entry point for the ResNet50 pipeline. Runs the requested stages: extract features from the image
    tiles, visualize the most correlated features with GradCAM, and train a Random Forest regressor
    to predict mechanosensation scores.
    """
    args = parse_args()
    features_location = os.path.join(RESNET50_EXPERIMENTS_DIR, args.run) if args.run else None
    save_location = os.path.join(RESNET50_EXPERIMENTS_DIR, args.output_run) if args.output_run else features_location
    check_before_running(args.stages, features_location, save_location, args.overwrite)

    with open(os.path.join(COMPILED_PATIENT_DATA_DIR, DICTIONARY_NAME), 'rb') as f:
        filtered_patient_dictionary = pickle.load(f)

    if 'extract' in args.stages:
        extracted_data, save_location = resnet50_initial_feature_correlation(filtered_patient_dictionary,
                                                                             save_location=save_location)
    else:
        with open(os.path.join(features_location, FEATURES_NAME), 'rb') as f:
            extracted_data = pickle.load(f)
        # The saved features include the scores used when they were extracted, which may be out of date
        extracted_data = update_mechano_scores(extracted_data, filtered_patient_dictionary)
        os.makedirs(save_location, exist_ok=True)

    if 'gradcam' in args.stages:
        resnet50_gradcam_analysis(extracted_data=extracted_data, save_location=save_location, overlay_images=10)

    if 'train' in args.stages:
        with open(os.path.join(COMPILED_PATIENT_DATA_DIR, PATIENT_SPLIT_NAME)) as f:
            patient_split = json.load(f)
        train_head(RandomForestHead(), extracted_data, patient_split, save_location=save_location)

    print(f"Finished {', '.join(s for s in STAGE_OUTPUTS if s in args.stages)}. Results are in {save_location}")


if __name__ == "__main__":
    main()
