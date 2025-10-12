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