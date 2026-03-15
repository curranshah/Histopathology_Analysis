import pandas as pd
import pickle
import sys
import os
import glob
import re
import json
from typing import Dict, List, Any, Union, Optional
from geneset_config import claude_mechanosensitive_receptor_genes_full, claude_mechanosensitive_ion_channels_genes_full
mechanosensation_genes = claude_mechanosensitive_ion_channels_genes_full+claude_mechanosensitive_receptor_genes_full
from directory_config import T7_4TB_TCGA_COAD_RNASEQ_DIR


# region Importing and Formatting Gene Expression Data
def extract_gene_data(tsv_file):
    """
    Extract gene data from tsv file

    :param tsv_file: The .tsv file containing the gene expression information

    :return: Pandas dataframe of gene expression information
    """

    df = pd.read_csv(tsv_file, sep='\t')
    df.columns = df.iloc[0]
    flattened_df = df.reset_index()

    # Extract column names
    column_names = flattened_df.iloc[0].tolist()

    # Create a new DataFrame using the correct column names and data
    # Skip the first row since it just contains the column names
    proper_df = pd.DataFrame(flattened_df.values[1:], columns=column_names)

    # Reset the index of the new DataFrame
    proper_df = proper_df.reset_index(drop=True)

    # Remove the first four rows that don't contain gene information
    proper_df = proper_df[4:]

    return proper_df

def extract_tpm_counts(root_folder):
    """
    Extract all patient gene expression data from raw data
    :param root_folder: The root folder where all the underlying subdirectories contain the .tsv file of the gene x count matrix
    :return: dictionary with patient_id as key and gene expression (tpm_unstranded)
    per gene as value
    """
    patient_dict = {}
    failure_list = []
    for patient_folder in os.listdir(root_folder):
        patient_path = os.path.join(root_folder, patient_folder)

        # Skip if not a directory
        if not os.path.isdir(patient_path):
            continue

        # Get the patient ID from the folder name
        patient_id = patient_folder

        # Find all TSV files in this patient folder
        tsv_files = glob.glob(os.path.join(patient_path, "*.tsv"))

        # df1 = extract_gene_data(tsv_files[0])
        try:
            df1 = extract_gene_data(tsv_files[0])
            df1 = df1[['gene_name', 'tpm_unstranded']]
            patient_dict[patient_id] = df1
        except:
            failure_list.append(patient_id)
            continue

    return patient_dict, failure_list
# endregion

def find_key_by_filename(association_dict, target_filename):
    """
    Find a key in the association dictionary by a filename value

    :param association_dict: Association dictionary correlating submitter_id (aliquot.submitter_id) with values including raw filenames
    :param target_filename: The target filename to lookup by
    :return: The key value corresponding with the target filename else None
    """
    for key, values in association_dict.items():
        if values['filename'] == target_filename:
            return key
    return None

def create_mechanosensation_score(expression_df, mechanosensation_gene_list=mechanosensation_genes):
    """
    Calculate a mechanosensation score as the mean TPM expression across mechanosensitive genes.

    :param expression_df: Pandas DataFrame with 'gene_name' and 'tpm_unstranded' columns
    :param mechanosensation_gene_list: List of gene names to include in the score. Defaults to the
    combined mechanosensitive ion channel and receptor gene lists from geneset_config
    :return: Mean TPM expression value across available mechanosensitive genes, or None if no genes found
    """
    dataframe_gene_index = expression_df.set_index('gene_name')
    dataframe_gene_index.index.name = None
    available_genes = [gene for gene in mechanosensation_gene_list if gene in dataframe_gene_index.index]
    missing_genes = [gene for gene in mechanosensation_gene_list if gene not in dataframe_gene_index.index]

    if len(available_genes) == 0:
        print("ERROR: No mechanosensation genes found!")
        return None

    # Get expression for available genes and transpose
    # Get expression for available genes
    mechano_expr_subset = dataframe_gene_index.loc[available_genes]

    # Convert tpm_unstranded to numeric from str
    mechano_expr_subset['tpm_unstranded'] = pd.to_numeric(mechano_expr_subset['tpm_unstranded'], errors='coerce')

    # Calculate score (mean expression across genes)
    mechano_score = mechano_expr_subset['tpm_unstranded'].mean()
    # print(f'Mechanoscore is: {mechano_score}')

    return mechano_score

def add_rnaseq_data(association_dict, rnaseq_data_root_folder):
    """
    Add corresponding rnaseq data for an aliquot to an association dictionary from the metadata
    :param association_dict: Association dictionary correlating submitter_id (aliquot.submitter_id) with values
    including raw filenames.  Before any additions
    :param rnaseq_data_root_folder: The folder containing subdirectories with the rna-seq information

    :return: Updated association dictionary and a list of any aliquot.submitter_ids that were unable to be updated
    """
    failure_list = []

    for folder in os.listdir(rnaseq_data_root_folder):
        data_path = os.path.join(rnaseq_data_root_folder, folder)

        # Skip if not a directory
        if not os.path.isdir(data_path):
            continue

        # Find all TSV files in this patient folder
        tsv_files = glob.glob(os.path.join(data_path, "*.tsv"))
        target_filename = os.path.basename(tsv_files[0])

        entity_submitter_id = find_key_by_filename(association_dict, target_filename)

        try:
            df1 = extract_gene_data(tsv_files[0])
            df1 = df1[['gene_name', 'tpm_unstranded']]
            mechano_score = create_mechanosensation_score(df1)
            gene_expression_dict = {
                'rnaseq_data' : df1
            }
            mechano_score_dict = {
                'mechano_score' : mechano_score
            }
            association_dict[entity_submitter_id].update(gene_expression_dict)
            association_dict[entity_submitter_id].update(mechano_score_dict)
        except:
            failure_list.append(target_filename)
            continue

    return association_dict, failure_list





# df = extract_gene_data(os.path.join(os.path.join(T7_4TB_TCGA_COAD_RNASEQ_DIR,'0a41ee42-3997-4fde-8928-c005b34bc0d9'),
# '640b257c-bbc3-4483-a7b5-191bb7ef5421.rna_seq.augmented_star_gene_counts.tsv'))