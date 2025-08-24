import os
import pickle

from directory_config import METADATA_DATA_DIR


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
    with open(pickled_association_dictionary, 'rb') as f:
        association_dictionary = pickle.load(f)

    return association_dictionary