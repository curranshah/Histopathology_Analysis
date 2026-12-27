"""
Check how much each gene drives the current mechanosensation score (the mean TPM across the gene list).

    python -m scripts.exploratory.check_gene_contributions
"""
import os

import numpy as np
import pandas as pd

from src.utils import utility_functions
from src.preprocessing.preprocessing_rnaseq import mechanosensation_genes
from directory_config import METADATA_DATA_DIR

INPUT_NAME = 'tcga_coad_rna-seq_metadata_aliquot_id_gene_expression_data.pkl'
LOW_EXPRESSION_TPM = 1


def load_gene_expression():
    """
    Load the TPM values of the mechanosensation genes for every primary tumor aliquot.
    :return: DataFrame of TPM values (aliquots x genes) and a Series of the saved mechano_scores
    """
    aliquots = utility_functions.load_pickled_association_dictionary(os.path.join(METADATA_DATA_DIR, INPUT_NAME))
    genes = set(mechanosensation_genes)
    expression, scores = {}, {}
    for aliquot_id, info in aliquots.items():
        is_primary_tumor = aliquot_id.split('-')[3].startswith('01')
        if 'rnaseq_data' not in info or not is_primary_tumor:
            continue
        rows = info['rnaseq_data']
        rows = rows[rows['gene_name'].isin(genes)]
        expression[aliquot_id] = pd.to_numeric(rows['tpm_unstranded']).groupby(rows['gene_name']).sum()
        scores[aliquot_id] = info['mechano_score']
    return pd.DataFrame(expression).T, pd.Series(scores)


def balanced_score(expression):
    """
    Score each aliquot as the mean z-score of log2(TPM + 1), so that all genes count equally. This uses
    every aliquot to standardize, so it is only for comparison. For modeling, use training patients only.
    """
    logged = np.log2(expression + 1)
    logged = logged.loc[:, logged.std() > 0]
    return ((logged - logged.mean()) / logged.std()).mean(axis=1)


def main():
    """
    Print each gene's share of the score and compare the score with a version that weighs genes equally.
    """
    expression, scores = load_gene_expression()
    average_tpm = expression.mean().sort_values(ascending=False)
    share = 100 * average_tpm / average_tpm.sum()

    print(f"{len(expression)} primary tumor aliquots, {expression.shape[1]} genes")
    print(pd.DataFrame({'mean TPM': average_tpm, 'share %': share, 'running total %': share.cumsum()})
          .head(12).round(1).to_string())
    print(f"Bottom half of genes: {share.iloc[len(share) // 2:].sum():.1f}% of the score")
    print(f"Genes averaging below {LOW_EXPRESSION_TPM} TPM: {(average_tpm < LOW_EXPRESSION_TPM).sum()}")
    print(f"Current score vs equally weighted score: spearman={scores.corr(balanced_score(expression), method='spearman'):.3f}")


if __name__ == "__main__":
    main()
