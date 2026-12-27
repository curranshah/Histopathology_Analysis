import argparse
import os
import pickle
from pathlib import Path

from src.utils import utility_functions
from src.preprocessing import preprocessing_invert_association_dictionary
from directory_config import METADATA_DATA_DIR, T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR, COMPILED_PATIENT_DATA_DIR

GENE_EXPRESSION_INPUT_NAME = 'tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl'
SLIDE_INPUT_NAME = 'tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl'
OUTPUT_NAME = 'tcga_coad_master_patient_dictionary.pkl'


def parse_args():
    """
    Read the command line options.
    :return: Namespace with overwrite (bool)
    """
    parser = argparse.ArgumentParser(description='Combine slide, tile path and gene expression data by patient.')
    parser.add_argument('--overwrite', action='store_true',
                        help='Replace the output file if it already exists')
    return parser.parse_args()


def main():
    """
    Invert the slide and gene expression dictionaries so that patients are the keys, add paths to the
    tiled images, combine both into a single master dictionary, and save it as a pickled file.
    """
    args = parse_args()

    output_path = os.path.join(COMPILED_PATIENT_DATA_DIR, OUTPUT_NAME)
    if os.path.exists(output_path) and not args.overwrite:
        raise SystemExit(f"{output_path} already exists. Use --overwrite to replace it.")

    # Without this check, an unplugged drive would silently produce a dictionary with no tile paths
    if not os.path.isdir(T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR):
        raise SystemExit(f"Tile folder not found: {T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR}. Is the T7 drive plugged in?")

    gene_expression_association_dictionary = utility_functions.load_pickled_association_dictionary(
        os.path.join(METADATA_DATA_DIR, GENE_EXPRESSION_INPUT_NAME))
    gene_expression_patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(
        association_dictionary=gene_expression_association_dictionary, data_orign_label='gene_expression_aliquot')

    slide_association_dictionary = utility_functions.load_pickled_association_dictionary(
        os.path.join(METADATA_DATA_DIR, SLIDE_INPUT_NAME))
    slide_patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(
        association_dictionary=slide_association_dictionary, data_orign_label='slide')

    # Create paths to the tiled images
    total_tiles = 0
    slides_without_tiles = []
    for patient_id, patient_info in slide_patient_dictionary.items():
        for slide_id, slide_info in patient_info['slide'].items():
            tile_dir = Path(T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR) / patient_id / slide_id
            png_files = [f for f in tile_dir.glob('*.png') if not f.name.startswith('.')]
            slide_info['tile_image_path'] = png_files

            total_tiles += len(png_files)
            if not png_files:
                slides_without_tiles.append(slide_id)

    if total_tiles == 0:
        raise SystemExit(f"No tiles found in {T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR}. Nothing was saved.")

    print(f"Total tiles: {total_tiles}")
    print(f"Slides without tiles: {len(slides_without_tiles)}")

    master_patient_dictionary = preprocessing_invert_association_dictionary.create_master_inverted_dictinary(
        slide_patient_dictionary, gene_expression_patient_dictionary)

    with open(output_path, 'wb') as f:
        pickle.dump(master_patient_dictionary, f)
    print(f"Saved {len(master_patient_dictionary)} patients to {output_path}")


if __name__ == "__main__":
    main()
