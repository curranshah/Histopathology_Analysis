import os

from src.preprocessing import preprocessing_image, preprocessing_directory
from directory_config import TILES_DATA_DIR, TEST_IMAGES_DATA_DIR, T7_4TB_TCGA_COAD_SLIDE_DIR

def main():
    """
    Process a single whole slide image: load, detect tissue, tile at level 1 with 512x512 tiles
    and 40% tissue threshold, and save tiles with metadata to the configured tile directory.
    """
    # slide_paths = preprocessing_directory.get_svs_images(T7_4TB_TCGA_COAD_SLIDE_DIR,10)
    # slide_path = slide_paths[2] # selecting third slide from the slide paths

    slide_path = os.path.join(TEST_IMAGES_DATA_DIR, "TCGA-A6-6780-01B-04-BS4.27AD6E4D-3AFA-4510-A89E-FD2474B510A7.svs")
    slide_id = preprocessing_image.get_slide_id_from_file(slide_path)
    slide = preprocessing_image.load_slide(slide_path=slide_path)
    properties = preprocessing_image.get_slide_properties(slide, return_properties=True)
    # print(properties)
    # preprocessing_image.get_slide_channel_information(slide)
    thumbnail, tissue_mask = preprocessing_image.detect_tissue_simple(slide)
    # preprocessing_image.plot_thumbnail_and_mask(thumbnail=thumbnail, tissue_mask=tissue_mask)
    boundary_info = preprocessing_image.find_tissue_boundary(
        slide_image=thumbnail, tissue_mask=tissue_mask, plot_bounding_box=False)
    tiles_pil, tiles_info = preprocessing_image.create_tiling(slide_image=slide, boundary_info=boundary_info, tile_size=512,
                                                              level=1, tissue_threshold=40)
    # preprocessing_image.plot_tiling(tiles=tiles_info)
    # preprocessing_image.debug_tile_coordinates(slide, boundary_info)
    # preprocessing_image.debug_actual_extraction(slide, boundary_info)
    preprocessing_image.save_tiles_with_metadata(extracted_tiles_rgb=tiles_pil, extracted_tiles_info=tiles_info,
                                                 slide_id=slide_id, savelocation=TILES_DATA_DIR)


if __name__ == "__main__":
    main()