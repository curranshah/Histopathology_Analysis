import json
import pickle
import os
import pandas as pd
import utility_functions
from src import preprocessing_rnaseq
from directory_config import METADATA_DATA_DIR, T7_4TB_TCGA_COAD_RNASEQ_DIR
from geneset_config import claude_mechanosensitive_receptor_genes_full, claude_mechanosensitive_ion_channels_genes_full



def main():
    pickled_dictionary = os.path.join(METADATA_DATA_DIR, "tcga_coad_rna-seq_metadata_aliquot_id.pkl")
    rnaseq_association_dictionary = utility_functions.load_pickled_association_dictionary(pickled_dictionary)
    rnaseq_association_dictionary, _ = preprocessing_rnaseq.add_rnaseq_data(rnaseq_association_dictionary,T7_4TB_TCGA_COAD_RNASEQ_DIR)

    utility_functions.pickle_metadata_dictionary(rnaseq_association_dictionary, "tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl")


if __name__ == "__main__":
    main()