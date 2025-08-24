import json


# Main purpose is to create a unified table connecting file names with
# patient_id (cases.submitter_id).  The issue is that the metadata format for each slide image is
# not consistent.  In one format we can directly pull the patient_id from the annotations array while
# in the other the annotations array is absent

# Slide metadata.json file
def extract_tcga_barcode(filename):
    """
    Take a filename where the first twelve characters are the TCGA barcode and
    follow the pattern TCGA-XX-XXXX
    :param filename: The filename
    :return: patient_id
    """

    return filename[:12]

def get_patient_id_from_filename(filepath):
    """
    Take a .svs filepath and return the patient_id (TCGA barcode) from the filename. It appears
    that the filenames start with the 12 character TCGA barcode following the pattern
    TCGA-XX-XXXX
    :param filepath: The filename of the .svs slide image (could be given the full file path)
    :return: patient_id
    """

def parse_slide_metadata_patient_id(slide_metadata_json):
    """
    Parse through the metadata for the slides and create a dictionary with patient_id as keys
    and a list of lists [[entity_submitter_id, file_name], [entity_submitter_id, file_name], ...]
    in case a patient has multiple slides associated.  Note that the entity_submitter_id is the same as
    slides.submitter_id in the sample sheets
    :param slide_metadata_json: The metadata json file

    :return: a dictionary correlating patient_id with entity_submitter_id and filename
    """
    association_dict = {}
    with open(slide_metadata_json, 'r') as file:
        slide_metadata = json.load(file)

    for slide in slide_metadata:
        try:
            entity_submitter_id = slide['associated_entities'][0]['entity_submitter_id']
            filename = slide['file_name']
            patient_id = entity_submitter_id[:12]
            if patient_id in association_dict:
                association_dict[patient_id].append([entity_submitter_id, filename])
            else:
                association_dict[patient_id] = [[entity_submitter_id, filename]]
        except(KeyError, IndexError):
            pass

    return association_dict

def parse_slide_metadata_slide_id(slide_metadata_json):
    """
    Parse through the metadata for the slides and create a dictionary with entity_submitter_id as keys
    and a dictionary {patient_id, file_name} in case a patient has multiple slides associated.
    Note that the entity_submitter_id is the same as slides.submitter_id in the sample sheets

    :param slide_metadata_json: The metadata json file

    :return: A dictionary correlating entity_submitter_id with patient_id, sample_submitter_id, and filename
    via dictionary of dictionaries
    """
    association_dict = {}
    with open(slide_metadata_json, 'r') as file:
        slide_metadata = json.load(file)
    repeated_ids = []
    for slide in slide_metadata:
        try:
            entity_submitter_id = slide['associated_entities'][0]['entity_submitter_id']
            filename = slide['file_name']
            patient_id = entity_submitter_id[:12]
            sample_submitter_id = entity_submitter_id[:16]
            if entity_submitter_id in association_dict:
                print(f'file already exists: {entity_submitter_id}')
                repeated_ids.append(entity_submitter_id)
                continue
            else:
                slide_info_dict = {
                    'patient_id': patient_id,
                    'sample_submitter_id': sample_submitter_id,
                    'filename': filename
                }
                association_dict[entity_submitter_id] = slide_info_dict
        except(KeyError, IndexError):
            pass

    return association_dict, repeated_ids

# RNA-seq metadata.json file

def parse_rnaseq_metadata_submitter_id(rnaseq_metadata_json):
    """
    Parse through the metadata file for the rnaseq data and create a dictionary with the entity_submitter_id
    (aliquots.submitter_id on the aliquot sample sheet) as the key and the patient_id, sample.submitter_id, and
    the filename as values
    :param rnaseq_metadata_json: The metadata json file

    :return: A dictionary correlating entity_submitter_id with patient_id, sample_submitter_id, and filename
    via dictionary of dictionaries
    """
    association_dict = {}
    
    with open(rnaseq_metadata_json, 'r') as file:
        rnaseq_metadata = json.load(file)

    repeated_ids = [] # list to capture any ids that might be repeated

    for rnaseq_file in rnaseq_metadata:
        try:
            entity_submitter_id = rnaseq_file['associated_entities'][0]['entity_submitter_id']
            filename = rnaseq_file['file_name']
            patient_id = entity_submitter_id[:12]
            sample_submitter_id = entity_submitter_id[:16]
            if entity_submitter_id in association_dict:
                print(f'file already exists: {entity_submitter_id}')
                repeated_ids.append(entity_submitter_id)
                continue
            else:
                slide_info_dict = {
                    'patient_id': patient_id,
                    'sample_submitter_id': sample_submitter_id,
                    'filename': filename
                }
                association_dict[entity_submitter_id] = slide_info_dict
        except(KeyError, IndexError):
            pass

    return association_dict, repeated_ids
