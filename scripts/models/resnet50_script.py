import pickle
from src.models.resnet50 import resnet50_feature_correlation, resnet50_gradcam_analysis

def main():
    dictionary_path = '../../data/compiled_patient_data/tcga_coad_filtered_primary_tumor_patient_dictionary.pkl'
    with open(dictionary_path, 'rb') as f:
        filtered_patient_dictionary_clean = pickle.load(f)

    extracted_data, save_location = resnet50_feature_correlation(filtered_patient_dictionary_clean)
    resnet50_gradcam_analysis(extracted_data=extracted_data,save_location=save_location)

if __name__ == "__main__":
    main()