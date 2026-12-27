import argparse
import os

from src.utils import utility_functions
from directory_config import METADATA_DATA_DIR, COMPILED_PATIENT_DATA_DIR

SEARCH_DIRS = [METADATA_DATA_DIR, COMPILED_PATIENT_DATA_DIR]


def parse_args():
    """
    Read the command line options.
    :return: Namespace with filename (str)
    """
    parser = argparse.ArgumentParser(description='Print the contents of a pickled dictionary.')
    parser.add_argument('filename',
                        help='Name of a .pkl file in data/metadata or data/compiled_patient_data')
    return parser.parse_args()


def find_dictionary(filename):
    """
    Find a pickled dictionary by name in the project's data folders.
    :param filename: Name of the .pkl file
    :return: Full path to the file. Exits with a list of available files if it isn't found
    """
    for directory in SEARCH_DIRS:
        path = os.path.join(directory, filename)
        if os.path.isfile(path):
            return path

    available = [name for directory in SEARCH_DIRS if os.path.isdir(directory)
                 for name in sorted(os.listdir(directory)) if name.endswith('.pkl')]
    raise SystemExit(f"{filename} not found. Available files:\n  " + "\n  ".join(available))


def main():
    """
    Load a pickled dictionary and print all key-value pairs. Useful for inspecting dictionary
    contents during development.
    """
    args = parse_args()
    dictionary = utility_functions.load_pickled_association_dictionary(find_dictionary(args.filename))

    for key, value in dictionary.items():
        print(f"key is: {key}")
        print(f"value is: {value}")


if __name__ == "__main__":
    main()
