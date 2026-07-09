"""Tool: run_differential_expression — lightweight DE via scipy (t-test + BH FDR).

Replaces pydeseq2 to stay within Render free-tier 512 MB RAM limit.
Uses log-CPM normalisation + Welch's t-test + Benjamini-Hochberg correction,
which is appropriate for well-powered RNA-seq experiments.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import false_discovery_control

from ..schemas import DEGene, DiffExpInput, DiffExpOutput


def run_differential_expression(inp: DiffExpInput) -> DiffExpOutput:
    """Run differential expression analysis (log-CPM + Welch t-test + BH FDR).

    Loads counts CSV (genes × samples) and metadata CSV (samples × conditions).
    Returns a ranked list of DEGenes sorted by adjusted p-value.
    """
    # ---- load data --------------------------------------------------------
    counts_df = pd.read_csv(inp.file_path, index_col=0)
    metadata_df = pd.read_csv(inp.metadata_path, index_col=0)

    # counts_df: rows=genes, cols=samples  →  transpose to samples × genes
    counts_T = counts_df.T.copy()

    # Align samples present in both files
    common = counts_T.index.intersection(metadata_df.index)
    counts_T = counts_T.loc[common]
    metadata_df = metadata_df.loc[common]

    # ---- log-CPM normalisation --------------------------------------------
    lib_sizes = counts_T.sum(axis=1)                        # per-sample total
    cpm = counts_T.div(lib_sizes, axis=0) * 1e6            # counts per million
    log_cpm = np.log2(cpm + 1)                             # log2(CPM + 1)

    # ---- split into groups ------------------------------------------------
    condition = metadata_df[inp.condition_col]
    levels = condition.unique().tolist()
    test_level = next(lv for lv in levels if lv != inp.ref_level)

    ref_idx = condition == inp.ref_level
    test_idx = condition == test_level

    ref_mat = log_cpm.loc[ref_idx].values    # shape: (n_ref, n_genes)
    test_mat = log_cpm.loc[test_idx].values  # shape: (n_test, n_genes)

    genes = log_cpm.columns.tolist()

    # ---- Welch t-test per gene --------------------------------------------
    t_stats, pvalues = stats.ttest_ind(test_mat, ref_mat, axis=0, equal_var=False)

    # log2 fold change: mean(test) - mean(ref) in log2-CPM space
    log2fc = test_mat.mean(axis=0) - ref_mat.mean(axis=0)

    # base mean (average expression across all samples, in CPM)
    base_mean = cpm.mean(axis=0).values

    # ---- BH FDR correction ------------------------------------------------
    # false_discovery_control expects 1-D array; replace NaN with 1.0
    pvalues_clean = np.where(np.isnan(pvalues), 1.0, pvalues)
    padj = false_discovery_control(pvalues_clean, method="bh")

    # ---- build results ----------------------------------------------------
    results_df = pd.DataFrame({
        "gene": genes,
        "log2FoldChange": log2fc,
        "pvalue": pvalues_clean,
        "padj": padj,
        "baseMean": base_mean,
    }).sort_values("padj").reset_index(drop=True)

    de_genes: list[DEGene] = [
        DEGene(
            gene=str(row.gene),
            log2FoldChange=float(row.log2FoldChange),
            pvalue=float(row.pvalue),
            padj=float(row.padj),
            baseMean=float(row.baseMean),
        )
        for row in results_df.itertuples()
    ]

    significant = [g for g in de_genes if g.padj < 0.05]
    top_genes = [g.gene for g in significant[:10]]

    return DiffExpOutput(
        results=de_genes,
        n_significant=len(significant),
        top_genes=top_genes,
    )
