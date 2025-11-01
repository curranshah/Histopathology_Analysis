## Main purpose is to create dictionary where the key is patient_id and the values are the associated information from the
# association dictionaries.


def invert_dictionary(association_dictionary, data_orign_label):
    """
    Create a new dictionary where the key is the patient_id and the values are the information from the
    association dictionary (rna-seq data, survival, etc.)
    :param association_dictionary: The created association_dictionary from the preprocessing functions to associate entity_id with metadata
    :param data_orign_label: label for the subtype of data that the association_dictionary is providing. Use 'gene_expression_aliquot' or 'slide'
    :return: patient_dictionary (key: patient_id, value: information)
    """
    patient_dictionary = {}
    for entity_submitter_id, sample_info in association_dictionary.items():
        patient_id = sample_info['patient_id']

        # Initialize patient if not exists
        if patient_id not in patient_dictionary:
            patient_dictionary[patient_id] = {}

        # Initialize gene_expression_aliquot category if not exists
        if data_orign_label not in patient_dictionary[patient_id]:
            patient_dictionary[patient_id][data_orign_label] = {}

        patient_dictionary[patient_id][data_orign_label][entity_submitter_id] = sample_info

    return patient_dictionary

def save_paths_tiled_images_in_dictionary(slide_patient_dictionary):
    """

    :param slide_patient_dictionary:
    :return:
    """


def create_master_inverted_dictinary(slide_patient_dictionary, gene_expression_patient_dictionary):
    """
    Combine the master patient dictionary by taking the patient_slide_dictionary and the patient_gene_expression dictionary
    and combine at the patient level.  Key will be patient_id and values will be slide_dictionary and gene_expression dictionary
    :param slide_patient_dictionary: dictioanry containing the patient slide information including paths to the tiled images
    :param gene_expression_patient_dictionary: dictioanry containing the patient gene expression information
    :return: master_patient_dictionary
    """

    master_patient_dictionary = {}

    # Step 1: Initialize master dictionary with slide data
    for patient_id in slide_patient_dictionary.keys():
        master_patient_dictionary[patient_id] = {
            'slide': slide_patient_dictionary[patient_id]['slide'],
            'gene_expression': {}
        }

    # Step 2: Add gene expression data for patients who have it
    for patient_id in gene_expression_patient_dictionary.keys():
        master_patient_dictionary[patient_id]['gene_expression'] = gene_expression_patient_dictionary[patient_id][
            'gene_expression_aliquot']

    return master_patient_dictionary