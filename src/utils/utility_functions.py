import os
import pickle
import json
from pathlib import Path

from directory_config import METADATA_DATA_DIR

# region Set device to Apple Metal, CUDA, or CPU in that order
def specify_device():
    """
    Function to specify which device the model should be located on.  Attempt to use Apple Metal as first resort, followed by
    CUDA, before settling on CPU
    :return: device specification
    """
    import torch


    # Use Apple Metal as first resort
    if torch.backends.mps.is_available():
        device = torch.device("mps")
    # Fall back to CUDA if available (for non-Mac systems)
    elif torch.cuda.is_available():
        device = torch.device("cuda")
    # Use CPU as last resort
    else:
        device = torch.device("cpu")

    return device
# endregion


def pickle_metadata_dictionary(metadata_dictionary,savename):
    """
    Save a pickled metadata dictionary
    :param metadata_dictionary: The metadata dictionary to be saved (written with parse_slide_metadata in mind)
    :param savename: The name to save the pickled file as (include .pkl)
    :return:
    """

    savelocation = os.path.join(METADATA_DATA_DIR, savename)

    with open(savelocation, 'wb') as f:
        pickle.dump(metadata_dictionary, f)

def load_pickled_association_dictionary(pickled_association_dictionary):
    """
    Load a pickled association dictionary from disk.
    :param pickled_association_dictionary: Full file path to the pickled .pkl file
    :return: The deserialized association dictionary
    """
    with open(pickled_association_dictionary, 'rb') as f:
        association_dictionary = pickle.load(f)

    return association_dictionary

def read_tile_metadata(tile_metadata_json):
    """
    Take the tile metadata file and readout the important information
    :param tile_metadata_json: sample_submittier_id_metadata.json file present in each tile/sample_submitter_id directory
    :return:
    """

    with open(tile_metadata_json, 'r') as f:
        tile_metadata = json.load(f)

    tile_metadata_dictionary = {}

    # Now iterate through each tile's metadata
    for tile_info in tile_metadata:

        coordinates = tile_info['coordinates']
        coordinates_level_0 = tile_info['coordinates_level_0']
        level = tile_info['level']
        tissue_percentage = tile_info['tissue_percentage']
        tile_id = tile_info['tile_id']
        filename = tile_info['filename']
        slide_id = tile_info['slide_id']

        tile_info_dict = {
            'coordinates' : coordinates,
            'coordinates_level_0' : coordinates_level_0,
            'level' : level,
            'tissue_percentage' : tissue_percentage,
            'tile_id' : tile_id,
            'slide_id' : slide_id
        }

        tile_metadata_dictionary[filename] = tile_info_dict

    return tile_metadata_dictionary

def add_tiled_image_paths(association_dictionary, tile_directory):
    """
    Add a parameter to the slide association dictionary that contains paths to each individual image tile
    :param association_dictionary:
    :return: updated association dictionary with paths to each individual tile
    """


    for slide_submitter_id, info_dict in association_dictionary.items():
        # print(slide_submitter_id)
        directory_path = Path(tile_directory) / slide_submitter_id
        if directory_path.exists():
            json_files = directory_path.glob("*.json")
            for json_file in json_files:
                tile_metadata_dictionary = read_tile_metadata(json_file)

        continue

test_path = '/data/tiles'
dictionary_name = "tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl"
pickled_dictionary = os.path.join(METADATA_DATA_DIR, dictionary_name)
association_dictionary = load_pickled_association_dictionary(pickled_dictionary)
add_tiled_image_paths(association_dictionary, tile_directory=test_path)