from src import preprocessing_image, preprocessing_directory
from config import T7_4TB_TCGA_COAD_SLIDE_DIR

def main():
    # slide_path = "../data/TCGA-AA-3672-01A-01-BS1.a0ceb6c5-20ba-4a0b-a957-2079ee83adb9.svs"
    slide_paths = preprocessing_directory.get_svs_images(T7_4TB_TCGA_COAD_SLIDE_DIR,10)
    slide_path = slide_paths[3]
    slide = preprocessing_image.load_slide(slide_path=slide_path)
    properties = preprocessing_image.get_slide_properties(slide, return_properties=True)
    print(properties)
    preprocessing_image.get_slide_channel_information(slide)
    thumbnail, tissue_mask = preprocessing_image.detect_tissue_simple(slide)
    preprocessing_image.plot_thumbnail_and_mask(thumbnail=thumbnail, tissue_mask=tissue_mask)
    boundary_info = preprocessing_image.find_tissue_boundary(
        slide_image=thumbnail, tissue_mask=tissue_mask, plot_bounding_box=True)
    tiles_pil, tiles_info = preprocessing_image.create_tiling(slide_image=slide, boundary_info=boundary_info, tile_size=512,
                                              level=1, tissue_threshold=40)
    preprocessing_image.plot_tiling(tiles=tiles_info)
    # preprocessing_image.debug_tile_coordinates(slide, boundary_info)
    # preprocessing_image.debug_actual_extraction(slide, boundary_info)

if __name__ == "__main__":
    main()