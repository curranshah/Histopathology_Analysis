import os
from src.utils import utility_functions
from src.preprocessing import preprocessing_invert_association_dictionary, preprocessing_image, \
    preprocessing_directory
from directory_config import METADATA_DATA_DIR, T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR, \
    T7_4TB_TCGA_COAD_SLIDE_DIR


def main():
    """
    Tile all TCGA-COAD whole slide images and save tiles with metadata. Loads the slide association
    dictionary, iterates over all .svs files, detects tissue, creates 512x512 tiles at level 1 with
    at least 40% tissue coverage, and saves tiles and metadata under each patient's directory.
    """
    dictionary_name = "tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl"
    pickled_dictionary = os.path.join(METADATA_DATA_DIR, dictionary_name)
    association_dictionary = utility_functions.load_pickled_association_dictionary(pickled_dictionary)

    patient_dictionary = preprocessing_invert_association_dictionary.invert_dictionary(association_dictionary=association_dictionary,
                                                                                       data_orign_label='slide')

    slide_paths = preprocessing_directory.get_svs_images(T7_4TB_TCGA_COAD_SLIDE_DIR)
    failed_ids = []
    for slide_path in slide_paths:
        print(slide_path)
        slide_id = preprocessing_image.get_slide_id_from_file(slide_path)
        # print(slide_id)
        patient_id = preprocessing_image.get_patient_id_from_slide_id(slide_id)
        # print(patient_id)
        patient_folder = os.path.join(T7_4TB_PROCESSED_TILES_TCGA_COAD_DIR, patient_id)
        os.makedirs(patient_folder, exist_ok=True)
        try:
            slide = preprocessing_image.load_slide(slide_path=slide_path)

            thumbnail, tissue_mask = preprocessing_image.detect_tissue_simple(slide)
            boundary_info = preprocessing_image.find_tissue_boundary(
                slide_image=thumbnail, tissue_mask=tissue_mask, plot_bounding_box=False)
            tiles_pil, tiles_info = preprocessing_image.create_tiling(slide_image=slide, boundary_info=boundary_info,
                                                                      tile_size=512,
                                                                      level=1, tissue_threshold=40)



            preprocessing_image.save_tiles_with_metadata(extracted_tiles_rgb=tiles_pil, extracted_tiles_info=tiles_info,
                                                         slide_id=slide_id, savelocation=patient_folder)
        except:
            failed_ids.append(slide_id)

    print(failed_ids)

if __name__ == "__main__":
    main()