import pickle
from src.models.resnet50 import resnet50_initial_feature_correlation, resnet50_gradcam_analysis, resnet50_random_forest_correlation

def main():
    """
    Entry point for running the ResNet50 random forest pipeline. Loads the filtered patient
    dictionary, loads pre-extracted features, and trains a Random Forest regressor to predict
    mechanosensation scores from ResNet50 image features.
    """
    dictionary_path = '../../data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary.pkl'
    with open(dictionary_path, 'rb') as f:
        filtered_patient_dictionary_clean = pickle.load(f)

    # extracted_data, save_location = resnet50_initial_feature_correlation(filtered_patient_dictionary_clean)
    # resnet50_gradcam_analysis(extracted_data=extracted_data,save_location=save_location, overlay_images=10)

    extracted_data_path = '../../experiments/resnet50/run_20251101_230746/extracted_features.pkl'
    with open(extracted_data_path, 'rb') as f:
        extracted_data = pickle.load(f)

    save_location = '../../experiments/resnet50/run_20251101_230746'

    rf_model = resnet50_random_forest_correlation(extracted_data=extracted_data, save_location=save_location)

    # rf_model_path = '../../experiments/resnet50/run_20251101_230746/rf_model.pkl'
    # with open(dictionary_path, 'rb') as f:
    #     rf_model = pickle.load(f)



if __name__ == "__main__":
    main()