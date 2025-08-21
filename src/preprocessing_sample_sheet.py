import json
import pickle
import os
import pandas as pd
from config import tcga_coad_slide_biospec_sample_tsv, tcga_coad_slide_biospec_slide_tsv

# Looking to create associations between the slide and the sample sheets based on slide_id.  Functions written based off
# of association dictionary created using preprocessing_metadata.parse_slide_metadata_slide_id

def load_association_dict(pickled_dataframe_path):
    with open(pickled_dataframe_path, 'rb') as f:
        association_dict = pickle.load(f)

    return association_dict

def add_slide_sample_sheet_data(association_dict, sample_sheet):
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
            # update the association dictionary to
            association_dict[slide_id].update(slide_sample_data)
        else:
            unmatched_count+=1
            unmatched_slides.append(slide_id)

    print(f"Matched: {matched_count}, Unmatched: {unmatched_count}")
    print(unmatched_slides)

    return association_dict

def add_sample_sample_sheet_data(association_dict, sample_sheet):
    return