import argparse
import os
import pickle

from directory_config import COMPILED_PATIENT_DATA_DIR

INPUT_NAME = 'tcga_coad_master_patient_dictionary.pkl'
OUTPUT_NAME = 'tcga_coad_filtered_primary_tumor_patient_dictionary.pkl'


def parse_args():
    """
    Read the command line options.
    :return: Namespace with overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Keep only patients with matched primary tumor slides and RNA-seq data.')
    parser.add_argument('--overwrite', action='store_true',
                        help='Replace the output file if it already exists')
    return parser.parse_args()


def main():
    """
    Filter the master patient dictionary to retain only patients that have matched primary tumor
    slides and gene expression aliquots. Adds a summary of tile counts and average mechanosensation
    scores to each sample pair, then saves the result as a new pickled dictionary.
    """
    args = parse_args()

    output_path = os.path.join(COMPILED_PATIENT_DATA_DIR, OUTPUT_NAME)
    if os.path.exists(output_path) and not args.overwrite:
        raise SystemExit(f"{output_path} already exists. Use --overwrite to replace it.")

    with open(os.path.join(COMPILED_PATIENT_DATA_DIR, INPUT_NAME), 'rb') as f:
        master_patient_dictionary = pickle.load(f)

    filtered_patient_dictionary = {}

    for patient_id in master_patient_dictionary.keys():
        filtered_patient_dictionary[patient_id] = {
            'sample_pairs': {}
        }

        slides = master_patient_dictionary[patient_id]['slide']
        aliquots = master_patient_dictionary[patient_id]['gene_expression']

        # Get sample_submitter_ids that have slides
        slide_sample_ids = {}
        for slide_id, slide_info in slides.items():
            sample_id = slide_info.get('sample_submitter_id')
            if sample_id:
                if sample_id not in slide_sample_ids:
                    slide_sample_ids[sample_id] = []
                slide_sample_ids[sample_id].append(slide_id)

        # Get sample_submitter_ids that have aliquots
        aliquot_sample_ids = {}
        for aliquot_id, aliquot_info in aliquots.items():
            sample_id = aliquot_info.get('sample_submitter_id')
            if sample_id:
                if sample_id not in aliquot_sample_ids:
                    aliquot_sample_ids[sample_id] = []
                aliquot_sample_ids[sample_id].append(aliquot_id)

        # Find matched sample_ids
        matched_sample_ids = set(slide_sample_ids.keys()) & set(aliquot_sample_ids.keys())

        # Filter to only primary tumor samples
        primary_matched_ids = {slide_id for slide_id in matched_sample_ids if '-01' in slide_id}

        # For each primary matched sample_id, create a pair
        for sample_id in primary_matched_ids:
            filtered_patient_dictionary[patient_id]['sample_pairs'][sample_id] = {
                'slides': {},
                'aliquots': {}
            }

            # Add the matched slides
            for slide_id in slide_sample_ids[sample_id]:
                filtered_patient_dictionary[patient_id]['sample_pairs'][sample_id]['slides'][slide_id] = slides[
                    slide_id]

            # Add the matched aliquots
            for aliquot_id in aliquot_sample_ids[sample_id]:
                filtered_patient_dictionary[patient_id]['sample_pairs'][sample_id]['aliquots'][aliquot_id] = aliquots[
                    aliquot_id]

    # Count summary statistics
    total_patients = len(filtered_patient_dictionary)
    patients_with_pairs = 0
    total_sample_pairs = 0
    total_slides = 0
    total_aliquots = 0

    for patient_id, data in filtered_patient_dictionary.items():
        num_pairs = len(data['sample_pairs'])
        if num_pairs > 0:
            patients_with_pairs += 1
            total_sample_pairs += num_pairs

            for sample_id, pair_data in data['sample_pairs'].items():
                total_slides += len(pair_data['slides'])
                total_aliquots += len(pair_data['aliquots'])

    print(f"Total patients: {total_patients}")
    print(f"Patients with at least one sample pair: {patients_with_pairs}")
    print(f"Total sample pairs: {total_sample_pairs}")
    print(f"Total slides in pairs: {total_slides}")
    print(f"Total aliquots in pairs: {total_aliquots}")

    # Create a new dictionary excluding patients with empty sample_pairs
    filtered_patient_dictionary_clean = {}

    for patient_id, data in filtered_patient_dictionary.items():
        if len(data['sample_pairs']) > 0:
            filtered_patient_dictionary_clean[patient_id] = data

    # Verify
    print(f"Patients before cleaning: {len(filtered_patient_dictionary)}")
    print(f"Patients after cleaning: {len(filtered_patient_dictionary_clean)}")

    for patient_id, data in filtered_patient_dictionary_clean.items():
        for sample_id, pair_data in data['sample_pairs'].items():

            # Count slides and tiles
            num_slides = len(pair_data['slides'])
            total_tiles = 0
            for slide_id, slide_info in pair_data['slides'].items():
                total_tiles += len(slide_info.get('tile_image_path', []))

            # Count aliquots and calculate average mechano_score
            num_aliquots = len(pair_data['aliquots'])
            mechano_scores = []
            for aliquot_id, aliquot_info in pair_data['aliquots'].items():
                score = aliquot_info.get('mechano_score')
                if score is not None:
                    mechano_scores.append(score)

            avg_mechano_score = sum(mechano_scores) / len(mechano_scores) if mechano_scores else None

            # Add summary to the pair
            pair_data['summary'] = {
                'num_slides': num_slides,
                'num_tiles': total_tiles,
                'num_aliquots': num_aliquots,
                'avg_mechano_score': avg_mechano_score,
                'mechano_scores': mechano_scores  # keep individual scores too
            }

    # Save the filtered dictionary
    with open(output_path, 'wb') as f:
        pickle.dump(filtered_patient_dictionary_clean, f)
    print(f"Saved to {output_path}")

if __name__ == "__main__":
    main()