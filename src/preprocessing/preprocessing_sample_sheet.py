import json
import pickle
import os
import pandas as pd
from directory_config import tcga_coad_slide_biospec_sample_tsv, tcga_coad_slide_biospec_slide_tsv

# Looking to create associations between the slide and the sample sheets based on slide_id.  Functions written based off
# of association dictionary created using preprocessing_metadata.parse_slide_metadata_slide_id

def load_association_dict(pickled_dataframe_path):
    """
    Load a pickled association dictionary from disk.
    :param pickled_dataframe_path: Full file path to the pickled .pkl file
    :return: The deserialized association dictionary
    """
    with open(pickled_dataframe_path, 'rb') as f:
        association_dict = pickle.load(f)

    return association_dict

def add_slide_sample_sheet_data(association_dict, sample_sheet):
    """
    Add information from the slide sample sheet to the association dictionary (information regarding the pathological
     information about the slide) and return the updated association dictionary

    :param association_dict: The association dictionary containing the slides.submitter_id as the key and values as patient_id,
    sample.submitter_id, and the filename (function written as if the association dictionary was just created from the metadata file)
    :param sample_sheet: The slide sample sheet that contains information about the slide (percent_follicular_component,
    percent_granulocyte_infiltration, percent_inflam_infiltration, percent_lymphocyte_infiltration, percent_monocyte_infiltration,
    percent_necrosis, percent_neutrophil_infiltration, percent_normal_cells, percent_rhabdoid_features, percent_sarcomatoid_features,
    percent_sarcomatoid_features, percent_stromal_cells, percent_tumor_cells, and percent_tumor_nuclei)

    :return: association dictionary with updated values
    """
    df = pd.read_csv(sample_sheet, sep='\t', na_values=["'--"])
    matched_count = 0
    unmatched_count = 0
    unmatched_slides = []

    for index, row in df.iterrows():
        slide_id = row['slides.submitter_id']
        if slide_id in association_dict:
            matched_count += 1
            slide_sample_data = {
                'percent_follicular_component' : row['slides.percent_follicular_component'],
                'percent_granulocyte_infiltration' : row['slides.percent_granulocyte_infiltration'],
                'percent_inflam_infiltration' : row['slides.percent_inflam_infiltration'],
                'percent_lymphocyte_infiltration' : row['slides.percent_lymphocyte_infiltration'],
                'percent_monocyte_infiltration' : row['slides.percent_monocyte_infiltration'],
                'percent_necrosis' : row['slides.percent_necrosis'],
                'percent_neutrophil_infiltration' : row['slides.percent_neutrophil_infiltration'],
                'percent_normal_cells' : row['slides.percent_normal_cells'],
                'percent_rhabdoid_features' : row['slides.percent_rhabdoid_features'],
                'percent_sarcomatoid_features' : row['slides.percent_sarcomatoid_features'],
                'percent_stromal_cells' : row['slides.percent_stromal_cells'],
                'percent_tumor_cells' : row['slides.percent_tumor_cells'],
                'percent_tumor_nuclei' : row['slides.percent_tumor_nuclei']
            }
            # update the association dictionary
            association_dict[slide_id].update(slide_sample_data)
        else:
            unmatched_count+=1
            unmatched_slides.append(slide_id)

    print(f"Matched: {matched_count}, Unmatched: {unmatched_count}")
    print(unmatched_slides)

    return association_dict

def add_sample_sample_sheet_data(association_dict, sample_sheet):
    """
    Add information from the sample sample sheet to the association dictionary (information regarding the tumor) and return the
    updated association dictionary

    :param association_dict: The association dictionary containing the slides.submitter_id as the key and values as patient_id,
    sample.submitter_id, the filename, and information from the slide sample sheet (function written as if the association dictionary
    had just been updated with the slide sample sheet)
    :param sample_sheet: The sample sample sheet that contains information about the sample (samples.sample_type, samples.specimen_type,
    samples.tissue_type, samples.tumor_descriptor)

    :return: association_dict with updated values
    """

    df = pd.read_csv(sample_sheet, sep='\t', na_values=["'--"])

    matched_count = 0
    unmatched_count = 0
    unmatched_samples = []

    # Iterate through the inputted association dictionary and find the sample_submitter_id
    for slide_id, slide_info in association_dict.items():
        sample_id = slide_info['sample_submitter_id']  # e.g., 'TCGA-AY-6197-01A'

        # Find the matching row in the sample sheet based on the sample_submitter_id
        sample_row = df[df['samples.submitter_id'] == sample_id]

        # Check if the sample row exists and if it does extract and update the association dictionary else note that that
        # sample did not have a match
        if not sample_row.empty:
            row = sample_row.iloc[0] # get the actual values from the sample_row (because sample_row is actually a pandas series)
            matched_count += 1
            sample_data = {
                'sample_type' : row['samples.sample_type'],
                'specimen_type' : row['samples.specimen_type'],
                'tissue_type' : row['samples.tissue_type'],
                'tumor_descriptor' : row['samples.tumor_descriptor']
            }
            # update the association dictionary
            association_dict[slide_id].update(sample_data)
        else:
            unmatched_count += 1
            unmatched_samples.append(sample_id)

    print(f"Matched: {matched_count}, Unmatched: {unmatched_count}")
    print(unmatched_samples)

    return association_dict
