import os
from directory_config import T7_4TB_TCGA_COAD_SLIDE_DIR, T7_4TB_TCGA_READ_SLIDE_DIR
# Main purpose is to iterate through the directories and only get the .svs images

def get_svs_filepath(directory_path):
    """
    Search in a directory path for a .svs slide image file path.  Expecting a directory named
    logs and a singular .svs file
    :param directory_path: The filepath for the directory containing the .svs slide image
    :return: A filepath for the .svs slide image
    """
    try:
        for filename in os.listdir(directory_path):
            if filename.endswith('.svs'):
                slide_path = os.path.join(directory_path, filename)
                return slide_path
        return None  # No .svs file found
    except (OSError, PermissionError) as e:
        print(f"Error accessing directory {directory_path}: {e}")
        return None

def get_svs_images(directory_path, number_of_slides = False):
    """
    Get a list of filepath to .svs slide images
    :param directory_path: The filepath for the directory containing all the subdirectories with
    .svs slide images
    :param number_of_slides: A parameter to cap the number of .svs file paths to return (for use in
    testing and debugging).  Default is False (no cap)
    :return: A list of filepaths to .svs slide images
    """

    counter = 0
    file_list = []

    for file_id in os.listdir(directory_path):
        case_path = os.path.join(directory_path, file_id)

        # Skip if not a directory
        if not os.path.isdir(case_path):
            continue

        slide_path = get_svs_filepath(case_path)

        # Check to make sure the file list is not having None appended
        if slide_path is not None:
            file_list.append(slide_path)
            counter += 1

        # Check to see if the number of slides to return is achieved
        if number_of_slides and counter >= number_of_slides:
            break

    return file_list

# slide_paths = get_svs_images(T7_4TB_TCGA_COAD_SLIDE_DIR, 3)

# print(slide_paths[2])